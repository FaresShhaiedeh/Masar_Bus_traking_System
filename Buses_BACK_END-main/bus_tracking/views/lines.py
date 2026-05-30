# bus_tracking/views/lines.py
"""
Bus line (route) views: BusLineViewSet.
"""

import logging

from django.db.models import Count, Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.core.cache import cache

from ..models import BusLine, BusLineStop, BusStop, Bus
from ..serializers import BusLineSerializer, BusStopWithOrderSerializer
from ._helpers import (
    is_truthy,
    build_cache_key,
    invalidate_busline_cache,
    ordered_stops_for_line,
    compute_cumulative_distances_from_point,
    latest_speed_kmh,
    ensure_safe_input,
    get_cache_version,
)

logger = logging.getLogger(__name__)


class BusLineViewSet(viewsets.ModelViewSet):
    queryset = BusLine.objects.all()
    serializer_class = BusLineSerializer

    def get_permissions(self):
        """Public read and write for testing."""
        return [AllowAny()]

    def get_queryset(self):
        queryset = BusLine.objects.all()
        if self.action in ('list', 'retrieve', 'stops_with_order', 'stops_with_eta'):
            return (
                queryset.annotate(stops_count=Count('line_stops', distinct=True))
                .prefetch_related(
                    Prefetch(
                        'line_stops',
                        queryset=BusLineStop.objects.select_related('bus_stop__location').order_by('order'),
                    )
                )
            )
        return queryset

    def list(self, request, *args, **kwargs):
        if is_truthy(request.query_params.get('no_cache')):
            return super().list(request, *args, **kwargs)

        cache_key = build_cache_key('bus-lines', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        response = super().list(request, *args, **kwargs)
        cache.set(cache_key, response.data, timeout=15)
        return response

    def perform_create(self, serializer):
        serializer.save()
        invalidate_busline_cache()

    def perform_update(self, serializer):
        serializer.save()
        invalidate_busline_cache()

    def perform_destroy(self, instance):
        instance.delete()
        invalidate_busline_cache()

    @action(detail=True, methods=['post'], url_path='add-stop')
    def add_stop(self, request, pk=None):
        bus_line = self.get_object()
        stop_id = request.data.get('stop_id')
        order = request.data.get('order')

        if not stop_id or order is None:
            return Response(
                {'detail': 'A stop_id and an order are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        bus_stop = get_object_or_404(BusStop, stop_id=stop_id)
        BusLineStop.objects.create(bus_line=bus_line, bus_stop=bus_stop, order=order)
        invalidate_busline_cache()
        return Response({'status': 'stop added successfully'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='update-stops')
    def update_stops(self, request, pk=None):
        """
        Replace all stops for a bus line with a new ordered list.
        Body: { "stops": [{"stop_id": 1}, {"stop_id": 2}, ...] }
        """
        bus_line = self.get_object()
        stops_data = request.data.get('stops', [])

        logger.info(f"[update_stops] Route: {bus_line.route_name}, received {len(stops_data)} stops")

        BusLineStop.objects.filter(bus_line=bus_line).delete()

        added_count = 0
        for index, stop_info in enumerate(stops_data):
            stop_id = stop_info.get('stop_id')
            if stop_id:
                try:
                    stop_id_int = int(stop_id) if isinstance(stop_id, str) else stop_id
                    bus_stop = BusStop.objects.get(stop_id=stop_id_int)
                    BusLineStop.objects.create(bus_line=bus_line, bus_stop=bus_stop, order=index + 1)
                    added_count += 1
                except BusStop.DoesNotExist:
                    logger.warning(f"[update_stops] Stop not found: {stop_id}")
                except Exception as e:
                    logger.error(f"[update_stops] Error adding stop {stop_id}: {e}")

        logger.info(f"[update_stops] Added {added_count} stops to route '{bus_line.route_name}'")
        invalidate_busline_cache()
        serializer = self.get_serializer(bus_line)
        return Response({'status': 'stops updated successfully', 'route': serializer.data}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def stops_with_order(self, request, pk=None):
        try:
            bus_line = self.get_object()
            prefetched_stops = getattr(bus_line, '_prefetched_objects_cache', {}).get('line_stops')
            if prefetched_stops is not None:
                bus_line_stops = sorted(prefetched_stops, key=lambda stop: stop.order)
            else:
                bus_line_stops = (
                    BusLineStop.objects.filter(bus_line=bus_line)
                    .select_related('bus_stop__location')
                    .order_by('order')
                )
            serializer = BusStopWithOrderSerializer(bus_line_stops, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except BusLine.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'], url_path='stops-with-eta')
    def stops_with_eta(self, request, pk=None):
        """
        Return ordered stops with real-time ETA for a given bus (pass ?bus_id=).
        """
        bus_line = self.get_object()
        stops = ordered_stops_for_line(bus_line)
        if not stops:
            return Response({'stops': [], 'eta_source': None}, status=status.HTTP_200_OK)

        bus_id = request.query_params.get('bus_id')
        if not bus_id:
            data = [
                {'stop_id': s.bus_stop.stop_id, 'stop_name': s.bus_stop.stop_name, 'order': s.order, 'eta_seconds': None}
                for s in stops
            ]
            return Response({'stops': data, 'eta_source': None}, status=status.HTTP_200_OK)

        try:
            bus_id_clean = ensure_safe_input(bus_id, 'bus_id')
        except ValidationError as exc:
            return Response({'detail': 'معرّف الحافلة غير صالح.', 'errors': exc.detail}, status=status.HTTP_400_BAD_REQUEST)

        if not bus_id_clean or not bus_id_clean.isdigit():
            return Response({'detail': 'bus_id يجب أن يكون رقمًا صحيحًا.'}, status=status.HTTP_400_BAD_REQUEST)

        bus = get_object_or_404(Bus, pk=int(bus_id_clean))
        if bus.bus_line_id != bus_line.route_id or not bus.current_location:
            data = [
                {'stop_id': s.bus_stop.stop_id, 'stop_name': s.bus_stop.stop_name, 'order': s.order, 'eta_seconds': None}
                for s in stops
            ]
            return Response({'stops': data, 'eta_source': 'bus_mismatch_or_no_location'}, status=status.HTTP_200_OK)

        arrival_threshold_km = 0.1
        speed_kmh = latest_speed_kmh(bus)
        lat = bus.current_location.latitude
        lon = bus.current_location.longitude
        start_idx, cum_dists_km = compute_cumulative_distances_from_point(lat, lon, stops, arrival_threshold_km)

        data = [
            {'stop_id': s.bus_stop.stop_id, 'stop_name': s.bus_stop.stop_name, 'order': s.order, 'eta_seconds': None}
            for s in stops
        ]

        for i, dist_km in enumerate(cum_dists_km):
            idx = start_idx + i
            if 0 <= idx < len(data):
                eta_seconds = int(dist_km / speed_kmh * 3600) if speed_kmh > 0 else None
                data[idx]['eta_seconds'] = eta_seconds
                data[idx]['eta_minutes'] = eta_seconds / 60 if eta_seconds is not None else None

        return Response({
            'stops': data,
            'eta_source': 'latest_speed_log',
            'speed_kmh': speed_kmh,
            'arrival_threshold_km': arrival_threshold_km,
            'start_index': start_idx,
        }, status=status.HTTP_200_OK)
