# bus_tracking/views/buses.py
"""
Bus views: BusViewSet (with update-location) and BusLocationLogViewSet.
"""

import datetime
import logging
import threading

import requests as http_requests
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import OuterRef, Prefetch, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from ..models import Alert, Bus, BusLine, BusLineStop, BusLocationLog, Driver, DriverAccessKey, Location
from ..serializers import ActiveBusSerializer, BusLocationLogSerializer, BusSerializer
from ._helpers import (
    build_cache_key,
    compute_cumulative_distances_from_point,
    ensure_safe_input,
    extract_driver_token,
    find_bus_position_on_route,
    haversine,
    invalidate_bus_cache,
    invalidate_driver_cache,
    is_truthy,
    latest_speed_kmh,
    ordered_stops_for_line,
    parse_limit,
    snap_point_to_segment,
)
from ._throttles import DriverLocationThrottle
from django.core.cache import cache

logger = logging.getLogger(__name__)

SNAPPING_THRESHOLD_KM = 0.2   # 200 m
ALERT_THRESHOLD_KM = 0.2      # 200 m
N8N_WEBHOOK_URL = 'http://localhost:5678/webhook/eta-analytics'


def _trigger_n8n_webhook(bus_id, stop_id, stop_name):
    """Fire-and-forget n8n arrival webhook in a background thread."""
    try:
        eta_time = timezone.now() - datetime.timedelta(minutes=5)
        payload = {
            "bus_id": str(bus_id),
            "station_id": str(stop_id),
            "station_name": stop_name,
            "estimated_arrival": eta_time.isoformat(),
            "actual_arrival": timezone.now().isoformat(),
        }
        http_requests.post(N8N_WEBHOOK_URL, json=payload, timeout=2)
    except Exception as e:
        logger.warning(f"[n8n Webhook] Could not reach webhook: {e}")


class BusLocationLogViewSet(viewsets.ModelViewSet):
    queryset = BusLocationLog.objects.all()
    serializer_class = BusLocationLogSerializer

    def get_permissions(self):
        """Public read and write for testing."""
        return [AllowAny()]


class BusViewSet(viewsets.ModelViewSet):
    queryset = Bus.objects.all()
    serializer_class = BusSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'active_buses', 'eta'):
            return [AllowAny()]
        # update_location is protected by its own token check, not session auth
        if self.action == 'update_location':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_queryset(self):
        latest_log = BusLocationLog.objects.filter(bus=OuterRef('pk')).order_by('-timestamp')
        return (
            Bus.objects.select_related('bus_line', 'current_location')
            .prefetch_related(
                Prefetch(
                    'current_driver',
                    queryset=Driver.objects.only('driver_id', 'driver_name', 'is_active', 'assigned_bus_id'),
                )
            )
            .annotate(
                last_update=Subquery(latest_log.values('timestamp')[:1]),
                current_speed=Subquery(latest_log.values('speed')[:1]),
            )
        )

    def get_serializer_class(self):
        if self.action in ('list', 'active_buses'):
            return ActiveBusSerializer
        return BusSerializer

    def _limited_queryset(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        limit = parse_limit(request.query_params.get('limit'), 250, 1500)
        return queryset[:limit]

    def list(self, request, *args, **kwargs):
        if is_truthy(request.query_params.get('no_cache')):
            serializer = self.get_serializer(self._limited_queryset(request), many=True)
            return Response(serializer.data)

        cache_key = build_cache_key('buses', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        serializer = self.get_serializer(self._limited_queryset(request), many=True)
        response_data = serializer.data
        cache.set(cache_key, response_data, timeout=8)
        return Response(response_data)

    def perform_create(self, serializer):
        qr_code = serializer.validated_data.get('qr_code_value')
        if qr_code == '':
            serializer.validated_data['qr_code_value'] = None
        serializer.save()
        invalidate_bus_cache()
        invalidate_driver_cache()

    def perform_update(self, serializer):
        qr_code = serializer.validated_data.get('qr_code_value')
        if qr_code == '':
            serializer.validated_data['qr_code_value'] = None
        serializer.save()
        invalidate_bus_cache()
        invalidate_driver_cache()

    def perform_destroy(self, instance):
        instance.delete()
        invalidate_bus_cache()
        invalidate_driver_cache()

    @action(detail=False, methods=['get'], url_path='active')
    def active_buses(self, request):
        """Return buses that sent a location update in the last 5 minutes."""
        if not is_truthy(request.query_params.get('no_cache')):
            cache_key = build_cache_key('buses', request)
            cached_response = cache.get(cache_key)
            if cached_response is not None:
                return Response(cached_response)

        time_threshold = timezone.now() - datetime.timedelta(minutes=5)
        active_bus_ids = (
            BusLocationLog.objects.filter(timestamp__gte=time_threshold)
            .values_list('bus_id', flat=True)
            .distinct()
        )

        limit = parse_limit(request.query_params.get('limit'), 160, 800)
        active_buses = (
            self.get_queryset()
            .filter(bus_id__in=active_bus_ids)
            .order_by('-last_update', 'bus_id')[:limit]
        )
        serializer = self.get_serializer(active_buses, many=True)
        response_data = serializer.data

        if not is_truthy(request.query_params.get('no_cache')):
            cache.set(build_cache_key('buses', request), response_data, timeout=5)

        return Response(response_data)

    # ------------------------------------------------------------------
    # Location upload – the hot path, protected by DriverLocationThrottle
    # ------------------------------------------------------------------
    @action(
        detail=True,
        methods=['post'],
        url_path='update-location',
        authentication_classes=[],
        permission_classes=[AllowAny],
        throttle_classes=[DriverLocationThrottle],
    )
    def update_location(self, request, pk=None):
        bus = self.get_object()

        # --- Token authentication ---
        driver_token = extract_driver_token(request)
        if not driver_token:
            return Response(
                {'error': 'رمز المصادقة مفقود. الرجاء تسجيل الدخول من تطبيق السائق.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            access_key = DriverAccessKey.objects.select_related('driver__assigned_bus').get(
                api_token=driver_token, is_active=True
            )
        except DriverAccessKey.DoesNotExist:
            return Response({'error': 'رمز المصادقة غير صالح.'}, status=status.HTTP_401_UNAUTHORIZED)

        # --- Device binding check ---
        device_id_raw = request.headers.get('X-Device-Id')
        if not device_id_raw:
            return Response(
                {'error': 'X-Device-Id header مطلوبة للمصادقة.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = ensure_safe_input(device_id_raw, 'device_id')
        except ValidationError as exc:
            return Response({'error': 'قيمة X-Device-Id غير صالحة.', 'details': exc.detail}, status=status.HTTP_400_BAD_REQUEST)

        if not device_id:
            return Response({'error': 'X-Device-Id header مطلوبة للمصادقة.'}, status=status.HTTP_400_BAD_REQUEST)

        if access_key.device_identifier and access_key.device_identifier != device_id:
            return Response({'error': 'تم تفعيل هذا الحساب على جهاز مختلف.'}, status=status.HTTP_403_FORBIDDEN)

        if access_key.driver.assigned_bus_id != bus.bus_id:
            return Response({'error': 'لا يمكن تحديث موقع حافلة غير مرتبطة بالسائق.'}, status=status.HTTP_403_FORBIDDEN)

        access_key.touch_login(device_id=device_id)

        # --- Parse coordinates ---
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        speed = request.data.get('speed')

        if latitude is None or longitude is None:
            return Response({'error': 'Latitude and longitude are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            lat = float(latitude)
            lon = float(longitude)
        except (ValueError, TypeError):
            return Response({'error': 'Invalid latitude or longitude format.'}, status=status.HTTP_400_BAD_REQUEST)

        # --- Route snapping ---
        ordered_stops = []
        if bus.bus_line:
            ordered_stops = ordered_stops_for_line(bus.bus_line)

        final_lat, final_lon = lat, lon
        is_snapped = False

        try:
            if ordered_stops and len(ordered_stops) >= 2:
                prev_idx, next_idx, segment_distance = find_bus_position_on_route(lat, lon, ordered_stops)

                if segment_distance < SNAPPING_THRESHOLD_KM:
                    stop_a = ordered_stops[prev_idx]
                    stop_b = ordered_stops[next_idx]

                    if (
                        stop_a.bus_stop and stop_a.bus_stop.location
                        and stop_b.bus_stop and stop_b.bus_stop.location
                    ):
                        snapped_lat, snapped_lon, _ = snap_point_to_segment(
                            lat, lon,
                            stop_a.bus_stop.location.latitude, stop_a.bus_stop.location.longitude,
                            stop_b.bus_stop.location.latitude, stop_b.bus_stop.location.longitude,
                        )
                        final_lat = snapped_lat
                        final_lon = snapped_lon
                        is_snapped = True
                        logger.debug(
                            f"[Snapping] Bus {bus.license_plate}: ({lat},{lon}) → ({final_lat},{final_lon}) "
                            f"dist={segment_distance*1000:.1f}m"
                        )
        except Exception as snap_err:
            logger.error(f"[Snapping] Bus {bus.license_plate}: {snap_err}", exc_info=True)

        # --- Persist location ---
        if is_snapped:
            current_location_obj = Location.objects.create(latitude=final_lat, longitude=final_lon)
            raw_location_obj = Location.objects.create(latitude=lat, longitude=lon)
        else:
            current_location_obj = Location.objects.create(latitude=lat, longitude=lon)
            raw_location_obj = current_location_obj

        bus.current_location = current_location_obj
        bus.save()

        BusLocationLog.objects.create(bus=bus, location=raw_location_obj, speed=speed, timestamp=timezone.now())

        # --- WebSocket broadcast ---
        try:
            channel_layer = get_channel_layer()
            if channel_layer:
                line_id = bus.bus_line.route_id if bus.bus_line else None
                line_name = bus.bus_line.route_name if bus.bus_line else None

                eta_payload = None
                try:
                    if ordered_stops:
                        arrival_threshold_km = 0.1
                        speed_kmh = latest_speed_kmh(bus)
                        try:
                            if speed is not None:
                                speed_kmh = max(float(speed), 0.0)
                        except (TypeError, ValueError):
                            pass

                        start_idx, cum_dists_km = compute_cumulative_distances_from_point(
                            final_lat, final_lon, ordered_stops, arrival_threshold_km
                        )

                        if start_idx < len(ordered_stops) and cum_dists_km:
                            eta_list = []
                            for i, dist_km in enumerate(cum_dists_km):
                                stop = ordered_stops[start_idx + i]
                                eta_seconds = int(dist_km / speed_kmh * 3600) if speed_kmh > 0 else None
                                eta_list.append({
                                    'stop_id': stop.bus_stop.stop_id,
                                    'stop_name': stop.bus_stop.stop_name,
                                    'order': stop.order,
                                    'eta_seconds': eta_seconds,
                                    'eta_minutes': (eta_seconds / 60) if eta_seconds is not None else None,
                                })

                            next_stop = ordered_stops[start_idx]
                            next_eta_seconds = eta_list[0]['eta_seconds'] if eta_list else None

                            # n8n arrival webhook – fire if very close to a stop
                            nearest_idx = (start_idx - 1) % len(ordered_stops) if start_idx > 0 else 0
                            last_stop = ordered_stops[nearest_idx]
                            dist_to_last = haversine(
                                final_lat, final_lon,
                                last_stop.bus_stop.location.latitude,
                                last_stop.bus_stop.location.longitude,
                            )
                            if dist_to_last <= 0.05:
                                threading.Thread(
                                    target=_trigger_n8n_webhook,
                                    args=(bus.bus_id, last_stop.bus_stop.stop_id, last_stop.bus_stop.stop_name),
                                    daemon=True,
                                ).start()

                            eta_payload = {
                                'speed_kmh': speed_kmh,
                                'arrival_threshold_km': arrival_threshold_km,
                                'next_stop': {
                                    'stop_id': next_stop.bus_stop.stop_id,
                                    'stop_name': next_stop.bus_stop.stop_name,
                                    'order': next_stop.order,
                                },
                                'eta_to_next_stop_seconds': next_eta_seconds,
                                'eta_to_next_stop_minutes': (next_eta_seconds / 60) if next_eta_seconds else None,
                                'eta_to_each_stop': eta_list,
                            }
                except Exception as calc_err:
                    logger.warning(f"[WebSocket] ETA calculation error for bus {bus.bus_id}: {calc_err}")

                async_to_sync(channel_layer.group_send)(
                    'bus_locations',
                    {
                        'type': 'bus_location_update',
                        'data': {
                            'bus_id': bus.bus_id,
                            'license_plate': bus.license_plate,
                            'latitude': final_lat,
                            'longitude': final_lon,
                            'speed': speed,
                            'current_speed': speed,
                            'line_id': line_id,
                            'bus_line_id': line_id,
                            'line_name': line_name,
                            'bus_line_name': line_name,
                            'timestamp': timezone.now().isoformat(),
                            **(eta_payload or {}),
                        },
                    },
                )
                logger.debug(f"[WebSocket] Broadcast complete for bus {bus.bus_id}")
        except Exception as e:
            logger.error(f"WebSocket broadcast error for bus {bus.bus_id}: {e}", exc_info=True)

        # --- Off-route alert ---
        try:
            if ordered_stops and len(ordered_stops) >= 2:
                prev_idx, next_idx, segment_distance = find_bus_position_on_route(lat, lon, ordered_stops)

                if segment_distance > ALERT_THRESHOLD_KM:
                    prev_stop_name = ordered_stops[prev_idx].bus_stop.stop_name if prev_idx >= 0 else "بداية الخط"
                    next_stop_name = (
                        ordered_stops[next_idx].bus_stop.stop_name
                        if next_idx < len(ordered_stops)
                        else "نهاية الخط"
                    )
                    Alert.objects.update_or_create(
                        bus=bus,
                        alert_type='OFF_ROUTE',
                        is_resolved=False,
                        defaults={
                            'message': (
                                f'الباص {bus.license_plate} خارج المسار! المسافة: {segment_distance:.2f} كم. '
                                f'كان يجب أن يكون بين محطة "{prev_stop_name}" ومحطة "{next_stop_name}".'
                            ),
                            'timestamp': timezone.now(),
                        },
                    )
                    logger.warning(
                        f"[Alert] Bus {bus.license_plate} OFF_ROUTE, {segment_distance:.2f} km from segment"
                    )
                else:
                    resolved = Alert.objects.filter(bus=bus, alert_type='OFF_ROUTE', is_resolved=False)
                    if resolved.exists():
                        resolved.update(is_resolved=True)
                        logger.info(f"[Alert] Bus {bus.license_plate} back on route, alerts resolved")
            elif len(ordered_stops) == 1:
                single_stop = ordered_stops[0]
                if single_stop.bus_stop and single_stop.bus_stop.location:
                    distance = haversine(
                        lat, lon,
                        single_stop.bus_stop.location.latitude,
                        single_stop.bus_stop.location.longitude,
                    )
                    if distance > ALERT_THRESHOLD_KM:
                        Alert.objects.update_or_create(
                            bus=bus,
                            alert_type='OFF_ROUTE',
                            is_resolved=False,
                            defaults={
                                'message': (
                                    f'الباص {bus.license_plate} بعيد عن المحطة الوحيدة '
                                    f'"{single_stop.bus_stop.stop_name}" بمسافة {distance:.2f} كم.'
                                ),
                                'timestamp': timezone.now(),
                            },
                        )
                    else:
                        Alert.objects.filter(bus=bus, alert_type='OFF_ROUTE', is_resolved=False).update(is_resolved=True)
        except Exception as e:
            logger.error(f"Alert checking error for bus {bus.bus_id}: {e}", exc_info=True)

        return Response({'status': f'Location updated for bus {bus.license_plate}'})

    @action(detail=True, methods=['get'], url_path='eta')
    def eta(self, request, pk=None):
        """Return ETA information for the bus to its next stops on its assigned route."""
        bus = self.get_object()
        if not bus.bus_line:
            return Response({
                'detail': 'Bus is not assigned to a route.',
                'speed_kmh': None, 'arrival_threshold_km': None,
                'next_stop': None, 'eta_to_next_stop_seconds': None, 'eta_to_each_stop': [],
            }, status=status.HTTP_200_OK)

        if not bus.current_location:
            return Response({
                'detail': 'Bus has no current location.',
                'speed_kmh': None, 'arrival_threshold_km': None,
                'next_stop': None, 'eta_to_next_stop_seconds': None, 'eta_to_each_stop': [],
            }, status=status.HTTP_200_OK)

        stops = ordered_stops_for_line(bus.bus_line)
        if not stops:
            return Response({
                'detail': 'Route has no stops.',
                'speed_kmh': None, 'arrival_threshold_km': None,
                'next_stop': None, 'eta_to_next_stop_seconds': None, 'eta_to_each_stop': [],
            }, status=status.HTTP_200_OK)

        arrival_threshold_km = 0.1
        speed_kmh = latest_speed_kmh(bus)
        lat = bus.current_location.latitude
        lon = bus.current_location.longitude
        start_idx, cum_dists_km = compute_cumulative_distances_from_point(lat, lon, stops, arrival_threshold_km)

        if start_idx >= len(stops) or not cum_dists_km:
            return Response({
                'detail': 'Bus is at the last stop or beyond route end.',
                'speed_kmh': speed_kmh, 'arrival_threshold_km': arrival_threshold_km,
                'next_stop': None, 'eta_to_next_stop_seconds': None, 'eta_to_each_stop': [],
            }, status=status.HTTP_200_OK)

        eta_list = []
        for i, dist_km in enumerate(cum_dists_km):
            stop_idx = (start_idx + i) % len(stops)
            stop = stops[stop_idx]
            eta_seconds = int(dist_km / speed_kmh * 3600) if speed_kmh > 0 else None
            eta_list.append({
                'stop_id': stop.bus_stop.stop_id,
                'stop_name': stop.bus_stop.stop_name,
                'order': stop.order,
                'eta_seconds': eta_seconds,
                'eta_minutes': (eta_seconds / 60) if eta_seconds is not None else None,
            })

        next_stop = stops[start_idx]
        return Response({
            'speed_kmh': speed_kmh,
            'arrival_threshold_km': arrival_threshold_km,
            'next_stop': {
                'stop_id': next_stop.bus_stop.stop_id,
                'stop_name': next_stop.bus_stop.stop_name,
                'order': next_stop.order,
            },
            'eta_to_next_stop_seconds': eta_list[0]['eta_seconds'] if eta_list else None,
            'eta_to_next_stop_minutes': eta_list[0]['eta_minutes'] if eta_list else None,
            'eta_to_each_stop': eta_list,
        }, status=status.HTTP_200_OK)
