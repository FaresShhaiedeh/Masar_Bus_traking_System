# bus_tracking/views.py

from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework.decorators import action, api_view, permission_classes # <-- IMPORT ADDED HERE
from rest_framework.response import Response
import datetime
import hashlib
from django.utils import timezone
from django.db import models, transaction
from django.db.models import Count, OuterRef, Prefetch, Subquery
from django.core.cache import cache
from .models import (
    Bus,
    BusLine,
    BusStop,
    Location,
    BusLocationLog,
    Alert,
    BusLineStop,
    Driver,
    Complaint,
    DriverAccessKey,
)
from .serializers import (BusSerializer, BusLineSerializer, BusStopSerializer,
                          LocationSerializer, BusLocationLogSerializer, AlertSerializer,
                          ActiveBusSerializer,
                          BusStopWithOrderSerializer, DriverSerializer, ComplaintSerializer, ComplaintCreateSerializer,
                          BusStopLiteSerializer, AlertListSerializer)
import math
import re
import requests
import threading
import datetime
from collections import defaultdict
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from typing import List, Dict, Optional, Tuple

SQL_SUSPICIOUS_PATTERN = re.compile(r"(--|;|/\*|\*/|\bunion\b|\bdrop\b|\binsert\b|\bdelete\b|\bupdate\b|\bxp_)", re.IGNORECASE)
SAFE_IDENTIFIER_PATTERN = re.compile(r'^[A-Za-z0-9_\-:@.]+$')


def _is_truthy(value: Optional[str]) -> bool:
    if value is None:
        return False
    return str(value).strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _parse_limit(raw_value: Optional[str], default: int, max_value: int) -> int:
    if raw_value is None:
        return default
    try:
        parsed = int(raw_value)
    except (TypeError, ValueError):
        return default
    return max(1, min(parsed, max_value))


def _get_cache_version(namespace: str) -> int:
    version_key = f'api:{namespace}:version'
    version = cache.get(version_key)
    if version is None:
        cache.set(version_key, 1, None)
        return 1
    return int(version)


def _bump_cache_version(namespace: str) -> None:
    version_key = f'api:{namespace}:version'
    if cache.get(version_key) is None:
        cache.set(version_key, 2, None)
        return

    try:
        cache.incr(version_key)
    except Exception:
        current = _get_cache_version(namespace)
        cache.set(version_key, current + 1, None)


def _build_cache_key(namespace: str, request) -> str:
    version = _get_cache_version(namespace)
    signature = hashlib.md5(request.get_full_path().encode('utf-8')).hexdigest()
    return f'api:{namespace}:v{version}:{signature}'


def _invalidate_bus_cache() -> None:
    _bump_cache_version('buses')


def _invalidate_driver_cache() -> None:
    _bump_cache_version('drivers')


def _invalidate_busstop_cache() -> None:
    _bump_cache_version('bus-stops')


def _invalidate_busline_cache() -> None:
    _bump_cache_version('bus-lines')
    _invalidate_busstop_cache()
    _invalidate_bus_cache()
    _invalidate_driver_cache()


def _extract_driver_token(request) -> Optional[str]:
    """Read Token/Bearer authorization header and return the token value."""
    auth_header = request.headers.get('Authorization') or request.META.get('HTTP_AUTHORIZATION')
    if not auth_header:
        return None
    auth_header = auth_header.strip()
    for prefix in ('Token ', 'Bearer '):
        if auth_header.startswith(prefix):
            return auth_header[len(prefix):].strip()
    return auth_header or None


def _normalize_plate(value: Optional[str]) -> str:
    """Normalize license plates by stripping separators and upper-casing alphanumerics."""
    if not value:
        return ''
    cleaned = re.sub(r'[^0-9A-Za-z\u0621-\u064A\u0660-\u0669]', '', value.upper())
    return cleaned

def _ensure_safe_input(value: Optional[str], field_name: str, *, allow_unicode: bool = False) -> Optional[str]:
    """Reject suspicious SQL payloads before touching the database layer."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return text
    if SQL_SUSPICIOUS_PATTERN.search(text):
        raise ValidationError({field_name: 'القيمة تتضمن رموزًا أو كلمات غير مسموحة.'})
    if not allow_unicode and not SAFE_IDENTIFIER_PATTERN.fullmatch(text):
        raise ValidationError({field_name: 'القيمة تحتوي أحرفًا غير مسموحة.'})
    return text

# --- Helper function for calculating distance ---
def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = (math.sin(dLat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dLon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    return distance


def _get_period_range(period: Optional[str]) -> Tuple[str, datetime.datetime, datetime.datetime]:
    now = timezone.now()
    key = (period or 'day').strip().lower()

    if key in {'week', 'weekly'}:
        start = now - datetime.timedelta(days=now.weekday())
        key = 'week'
    elif key in {'month', 'monthly'}:
        start = now.replace(day=1)
        key = 'month'
    else:
        start = now
        key = 'day'

    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    return key, start, now


def _sum_distance_from_logs(logs) -> Tuple[float, int]:
    total = 0.0
    points = 0
    prev_location = None
    for log in logs:
        location = log.location
        if not location:
            continue
        points += 1
        if prev_location is not None:
            total += haversine(
                prev_location.latitude,
                prev_location.longitude,
                location.latitude,
                location.longitude,
            )
        prev_location = location
    return total, points

def _point_to_segment_distance(point_lat: float, point_lon: float, 
                                seg_start_lat: float, seg_start_lon: float,
                                seg_end_lat: float, seg_end_lon: float) -> float:
    """
    حساب أقرب مسافة من نقطة إلى مقطع خطي (بين محطتين).
    Calculate the perpendicular distance from a point to a line segment.
    Returns distance in km.
    """
    # Convert to radians for calculation
    p_lat, p_lon = math.radians(point_lat), math.radians(point_lon)
    a_lat, a_lon = math.radians(seg_start_lat), math.radians(seg_start_lon)
    b_lat, b_lon = math.radians(seg_end_lat), math.radians(seg_end_lon)
    
    # Vector from A to B
    ab_lat = b_lat - a_lat
    ab_lon = b_lon - a_lon
    
    # Vector from A to P
    ap_lat = p_lat - a_lat
    ap_lon = p_lon - a_lon
    
    # Project point P onto line AB
    ab_sq = ab_lat * ab_lat + ab_lon * ab_lon
    
    if ab_sq == 0:
        # A and B are the same point
        return haversine(point_lat, point_lon, seg_start_lat, seg_start_lon)
    
    # Parameter t represents position along segment (0=A, 1=B)
    t = max(0, min(1, (ap_lat * ab_lat + ap_lon * ab_lon) / ab_sq))
    
    # Closest point on segment
    closest_lat = math.degrees(a_lat + t * ab_lat)
    closest_lon = math.degrees(a_lon + t * ab_lon)
    
    return haversine(point_lat, point_lon, closest_lat, closest_lon)

def _snap_point_to_segment(point_lat: float, point_lon: float, 
                           seg_start_lat: float, seg_start_lon: float,
                           seg_end_lat: float, seg_end_lon: float) -> Tuple[float, float, float]:
    """
    Projects GPS point (point_lat, point_lon) onto segment (A -> B).
    Returns: (snapped_lat, snapped_lon, distance_km)
    """
    # Conversions to radians
    p_lat, p_lon = math.radians(point_lat), math.radians(point_lon)
    a_lat, a_lon = math.radians(seg_start_lat), math.radians(seg_start_lon)
    b_lat, b_lon = math.radians(seg_end_lat), math.radians(seg_end_lon)
    
    ab_lat = b_lat - a_lat
    ab_lon = b_lon - a_lon
    ap_lat = p_lat - a_lat
    ap_lon = p_lon - a_lon
    
    ab_sq = ab_lat * ab_lat + ab_lon * ab_lon
    if ab_sq == 0:
        dist = haversine(point_lat, point_lon, seg_start_lat, seg_start_lon)
        return seg_start_lat, seg_start_lon, dist
        
    t = max(0, min(1, (ap_lat * ab_lat + ap_lon * ab_lon) / ab_sq))
    
    closest_lat = math.degrees(a_lat + t * ab_lat)
    closest_lon = math.degrees(a_lon + t * ab_lon)
    
    dist = haversine(point_lat, point_lon, closest_lat, closest_lon)
    return closest_lat, closest_lon, dist

def _find_bus_position_on_route(lat: float, lon: float, stops: List) -> Tuple[int, int, float]:
    """
    تحديد موقع الباص على المسار - بين أي محطتين.
    Find which segment the bus is on (between which two stops).
    
    Returns:
        (prev_stop_index, next_stop_index, min_distance_to_segment_km)
    """
    if not stops or len(stops) < 2:
        return (-1, -1, float('inf'))
    
    min_segment_distance = float('inf')
    best_prev_idx = 0
    best_next_idx = 1
    
    # Check distance to each segment between consecutive stops
    for i in range(len(stops) - 1):
        stop_a = stops[i]
        stop_b = stops[i + 1]
        
        if not (stop_a.bus_stop and stop_a.bus_stop.location and 
                stop_b.bus_stop and stop_b.bus_stop.location):
            continue
            
        dist = _point_to_segment_distance(
            lat, lon,
            stop_a.bus_stop.location.latitude, stop_a.bus_stop.location.longitude,
            stop_b.bus_stop.location.latitude, stop_b.bus_stop.location.longitude
        )
        
        if dist < min_segment_distance:
            min_segment_distance = dist
            best_prev_idx = i
            best_next_idx = i + 1
    
    return (best_prev_idx, best_next_idx, min_segment_distance)

# --- Helper functions for ETA calculation ---
def _latest_speed_kmh(bus: Bus, default_speed_kmh: float = 30.0) -> float:
    """
    Returns the latest reported speed for a bus in km/h.
    Falls back to default_speed_kmh when missing/invalid/too low.
    """
    log = (
        BusLocationLog.objects.filter(bus=bus)
        .order_by('-timestamp')
        .first()
    )
    try:
        speed = float(log.speed) if log and log.speed is not None else default_speed_kmh
    except (TypeError, ValueError):
        speed = default_speed_kmh
    # Treat extremely low speeds as effectively stopped; use default to avoid INF ETA
    if speed < 3.0:  # km/h
        return default_speed_kmh
    return speed

def _ordered_stops_for_line(bus_line: BusLine) -> List[BusLineStop]:
    if not bus_line:
        return []
    version = _get_cache_version('bus-lines')
    cache_key = f"bus_line_stops:v{version}:{bus_line.route_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    stops = list(BusLineStop.objects.filter(bus_line=bus_line).select_related('bus_stop__location').order_by('order'))
    cache.set(cache_key, stops, 3600)
    return stops


def _compute_cumulative_distances_from_point(lat: float, lon: float, stops: List[BusLineStop], arrival_threshold_km: float = 0.1) -> Tuple[int, List[float]]:
    """
    Given a starting point (lat, lon) and an ordered list of BusLineStop, compute cumulative
    distances (in km) from that point to each stop in circular route order.

    Logic:
    - Find nearest stop index by straight-line distance.
    - If within arrival_threshold_km, consider the bus as "at" that stop and start from next stop.
    - Otherwise, start from the nearest stop.
    - Calculate distances in circular order (after last stop, wrap to first)
    Returns (start_index, cumulative_distances_in_circular_order)
    where cumulative_distances[i] corresponds to distance to the i-th stop in circular sequence.
    """
    if not stops:
        return 0, []

    # Find nearest stop
    distances_to_stops = [
        haversine(lat, lon, s.bus_stop.location.latitude, s.bus_stop.location.longitude)
        for s in stops
    ]
    nearest_idx = int(min(range(len(stops)), key=lambda i: distances_to_stops[i]))

    # Decide start index
    if distances_to_stops[nearest_idx] <= arrival_threshold_km and nearest_idx < len(stops) - 1:
        start_idx = (nearest_idx + 1) % len(stops)
    else:
        start_idx = nearest_idx

    # Build cumulative distances in circular order
    cum_dists: List[float] = []
    
    # Distance from current position to first target stop
    first_stop_loc = stops[start_idx].bus_stop.location
    total = haversine(lat, lon, first_stop_loc.latitude, first_stop_loc.longitude)
    cum_dists.append(total)

    # Add distances between subsequent stops in circular order
    current_idx = start_idx
    for i in range(1, len(stops)):
        prev_idx = current_idx
        current_idx = (start_idx + i) % len(stops)
        
        prev_loc = stops[prev_idx].bus_stop.location
        cur_loc = stops[current_idx].bus_stop.location
        seg = haversine(prev_loc.latitude, prev_loc.longitude, cur_loc.latitude, cur_loc.longitude)
        total += seg
        cum_dists.append(total)

    return start_idx, cum_dists


class DriverAuthView(APIView):
    """Authenticate drivers using access codes and bind them to a single device."""

    permission_classes = [AllowAny]

    def post(self, request):
        driver_code = request.data.get('driver_code')
        bus_id_raw = request.data.get('bus_id')
        bus_number_raw = request.data.get('bus_number') or request.data.get('license_plate')
        device_id = request.data.get('device_id')

        try:
            driver_code = _ensure_safe_input(driver_code, 'driver_code')
            device_id = _ensure_safe_input(device_id, 'device_id')
            bus_id_raw = _ensure_safe_input(bus_id_raw, 'bus_id') if bus_id_raw not in (None, '') else None
            if bus_number_raw:
                bus_number_raw = _ensure_safe_input(bus_number_raw, 'bus_number', allow_unicode=True)
        except ValidationError as exc:
            return Response(
                {'detail': 'المدخلات تحتوي على أحرف غير مسموحة.', 'errors': exc.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bus_number = (bus_number_raw or '').strip()
        bus_number = bus_number if bus_number else None

        bus_id_value = str(bus_id_raw).strip() if bus_id_raw not in (None, '') else None

        if not driver_code or not device_id or (not bus_id_value and not bus_number):
            return Response(
                {'detail': 'الرجاء إدخال رمز السائق، نمرة الحافلة (أو رقمها الداخلي)، ومعرف الجهاز.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bus_id_int: Optional[int] = None
        if bus_id_value:
            try:
                bus_id_int = int(bus_id_value)
            except (TypeError, ValueError):
                return Response({'detail': 'رقم الحافلة غير صالح.'}, status=status.HTTP_400_BAD_REQUEST)

        normalized_plate = _normalize_plate(bus_number)

        try:
            access_key = DriverAccessKey.objects.select_related(
                'driver__assigned_bus__bus_line'
            ).get(access_code=driver_code, is_active=True)
        except DriverAccessKey.DoesNotExist:
            return Response(
                {'detail': 'رمز الدخول غير صحيح أو غير مفعل.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )


        driver = access_key.driver
        bus = driver.assigned_bus
        if not bus:
            return Response(
                {'detail': 'هذا السائق غير مرتبط بأي حافلة.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        identifier_matches = False
        if bus_id_int is not None and bus.bus_id == bus_id_int:
            identifier_matches = True

        if not identifier_matches and normalized_plate:
            stored_plate = _normalize_plate(bus.license_plate)
            if not stored_plate:
                return Response(
                    {'detail': 'لا يوجد رقم لوحة مسجل لهذه الحافلة. تواصل مع المشرف.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            identifier_matches = stored_plate == normalized_plate

        if not identifier_matches:
            return Response(
                {'detail': 'هذه الحافلة غير مرتبطة بالسائق المحدد.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if access_key.device_identifier and access_key.device_identifier != device_id:
            return Response(
                {'detail': 'تم تفعيل الحساب على جهاز آخر. تواصل مع المشرف لإعادة التعيين.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        token = access_key.issue_token()
        access_key.touch_login(device_id=device_id)

        line = bus.bus_line
        line_id = line.route_id if line else None
        line_name = line.route_name if line else None

        return Response({
            'driver_token': token,
            'driver_id': driver.driver_id,
            'driver_name': driver.driver_name,
            'bus': {
                'bus_id': bus.bus_id,
                'license_plate': bus.license_plate,
                'line_id': line_id,
                'line_name': line_name,
            },
        }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([AllowAny])
def fleet_performance(request):
    """
    API endpoint for n8n to fetch completed trips/logs in the last X hours
    to analyze route compliance and driver performance.
    """
    hours = int(request.GET.get('hours', 6))
    time_threshold = timezone.now() - datetime.timedelta(hours=hours)

    buses = list(
        Bus.objects.filter(bus_line__isnull=False)
        .select_related('bus_line')
        .only('bus_id', 'license_plate', 'bus_line_id', 'bus_line__route_id', 'bus_line__route_name')
    )

    if not buses:
        return Response([], status=status.HTTP_200_OK)

    bus_ids = [bus.bus_id for bus in buses]
    line_ids = sorted({bus.bus_line_id for bus in buses if bus.bus_line_id})

    driver_name_by_bus_id = {
        access_key.driver.assigned_bus_id: access_key.driver.driver_name
        for access_key in DriverAccessKey.objects.filter(
            is_active=True,
            driver__assigned_bus_id__in=bus_ids,
        ).select_related('driver')
    }

    logs_by_bus_id = defaultdict(list)
    for log in (
        BusLocationLog.objects.filter(
            bus_id__in=bus_ids,
            timestamp__gte=time_threshold,
            location__isnull=False,
        )
        .select_related('location')
        .only('bus_id', 'location__latitude', 'location__longitude', 'timestamp')
        .order_by('bus_id', 'timestamp')
    ):
        logs_by_bus_id[log.bus_id].append(log)

    stops_by_line_id = defaultdict(list)
    for line_stop in (
        BusLineStop.objects.filter(bus_line_id__in=line_ids)
        .select_related('bus_stop__location')
        .only(
            'bus_line_id',
            'order',
            'bus_stop__location__latitude',
            'bus_stop__location__longitude',
        )
        .order_by('bus_line_id', 'order')
    ):
        stops_by_line_id[line_stop.bus_line_id].append(line_stop)

    data = []

    for bus in buses:
        logs = logs_by_bus_id.get(bus.bus_id, [])
        if not logs:
            continue

        driver_name = driver_name_by_bus_id.get(bus.bus_id, "غير محدد")
        ordered_stops = stops_by_line_id.get(bus.bus_line_id, [])
        planned_path = [
            {"lat": stop.bus_stop.location.latitude, "lon": stop.bus_stop.location.longitude}
            for stop in ordered_stops
            if stop.bus_stop and stop.bus_stop.location
        ]

        actual_path = [
            {"lat": log.location.latitude, "lon": log.location.longitude} 
            for log in logs
        ]
        
        data.append({
            "bus_id": bus.bus_id,
            "license_plate": bus.license_plate,
            "driver_name": driver_name,
            "planned_path": planned_path,
            "actual_path": actual_path
        })
        
    return Response(data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def bus_distance_report(request):
    period, start_time, end_time = _get_period_range(request.query_params.get('period'))
    total_buses = Bus.objects.count()
    limit = _parse_limit(request.query_params.get('limit'), total_buses, max(total_buses, 1))

    buses = (
        Bus.objects.select_related('bus_line')
        .only('bus_id', 'license_plate', 'bus_line__route_id', 'bus_line__route_name')
        .order_by('bus_id')
    )[:limit]

    results = []
    total_distance = 0.0

    for bus in buses:
        logs = (
            BusLocationLog.objects.filter(
                bus=bus,
                timestamp__gte=start_time,
                timestamp__lte=end_time,
                location__isnull=False,
            )
            .select_related('location')
            .only('location__latitude', 'location__longitude', 'timestamp')
            .order_by('timestamp')
        )

        distance_km, points_count = _sum_distance_from_logs(logs)
        total_distance += distance_km

        results.append({
            'bus_id': bus.bus_id,
            'license_plate': bus.license_plate,
            'route_id': bus.bus_line.route_id if bus.bus_line else None,
            'route_name': bus.bus_line.route_name if bus.bus_line else 'غير مرتبط',
            'distance_km': round(distance_km, 3),
            'points': points_count,
        })

    results.sort(key=lambda row: row['distance_km'], reverse=True)

    return Response({
        'period': period,
        'start': start_time.isoformat(),
        'end': end_time.isoformat(),
        'total_distance_km': round(total_distance, 3),
        'buses': results,
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def stop_frequency_report(request):
    period, start_time, end_time = _get_period_range(request.query_params.get('period'))
    limit = _parse_limit(request.query_params.get('limit'), 200, 2000)
    threshold_km = float(request.query_params.get('threshold_km', 0.05))
    cooldown_minutes = int(request.query_params.get('cooldown_minutes', 4))
    line_id = request.query_params.get('line_id')

    lines = BusLine.objects.all().order_by('route_id')
    if line_id:
        try:
            lines = lines.filter(route_id=int(line_id))
        except (TypeError, ValueError):
            lines = lines.none()

    records = []

    for line in lines:
        stops = list(
            BusLineStop.objects.filter(bus_line=line)
            .select_related('bus_stop__location')
            .order_by('order')
        )
        if not stops:
            continue

        logs = (
            BusLocationLog.objects.filter(
                bus__bus_line=line,
                timestamp__gte=start_time,
                timestamp__lte=end_time,
                location__isnull=False,
            )
            .select_related('location', 'bus')
            .only('bus_id', 'location__latitude', 'location__longitude', 'timestamp')
            .order_by('timestamp')
        )

        if not logs.exists():
            continue

        arrival_times = defaultdict(list)
        last_seen = {}

        for log in logs:
            location = log.location
            if not location:
                continue

            for stop in stops:
                stop_location = stop.bus_stop.location
                if not stop_location:
                    continue

                distance = haversine(
                    location.latitude,
                    location.longitude,
                    stop_location.latitude,
                    stop_location.longitude,
                )

                if distance <= threshold_km:
                    key = (stop.bus_stop.stop_id, log.bus_id)
                    last_time = last_seen.get(key)
                    if last_time is not None:
                        delta = (log.timestamp - last_time).total_seconds()
                        if delta < cooldown_minutes * 60:
                            continue

                    last_seen[key] = log.timestamp
                    arrival_times[stop.bus_stop.stop_id].append(log.timestamp)

        for stop in stops:
            stop_id = stop.bus_stop.stop_id
            times = sorted(arrival_times.get(stop_id, []))
            intervals = 0
            avg_minutes = None

            if len(times) >= 2:
                diffs = [
                    (times[i + 1] - times[i]).total_seconds() / 60
                    for i in range(len(times) - 1)
                ]
                intervals = len(diffs)
                avg_minutes = sum(diffs) / intervals if intervals else None

            records.append({
                'route_id': line.route_id,
                'route_name': line.route_name,
                'stop_id': stop_id,
                'stop_name': stop.bus_stop.stop_name,
                'avg_headway_minutes': avg_minutes,
                'arrivals': len(times),
                'intervals': intervals,
            })

    records.sort(
        key=lambda row: (
            row['avg_headway_minutes'] is None,
            -(row['avg_headway_minutes'] or 0),
        )
    )

    if limit:
        records = records[:limit]

    return Response({
        'period': period,
        'start': start_time.isoformat(),
        'end': end_time.isoformat(),
        'threshold_km': threshold_km,
        'cooldown_minutes': cooldown_minutes,
        'records': records,
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def dashboard_metrics(request):
    """Fast aggregate metrics endpoint used by dashboard startup and refresh."""
    no_cache = _is_truthy(request.query_params.get('no_cache'))
    cache_key = 'api:dashboard:metrics:v1'

    if not no_cache:
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached, status=status.HTTP_200_OK)

    now = timezone.now()
    active_threshold = now - datetime.timedelta(minutes=5)

    payload = {
        'total_buses': Bus.objects.count(),
        'active_buses': BusLocationLog.objects.filter(
            timestamp__gte=active_threshold
        ).values('bus_id').distinct().count(),
        'total_routes': BusLine.objects.count(),
        'total_stops': BusStop.objects.count(),
        'active_alerts': Alert.objects.filter(is_resolved=False).count(),
        'generated_at': now.isoformat(),
    }

    if not no_cache:
        cache.set(cache_key, payload, timeout=10)

    return Response(payload, status=status.HTTP_200_OK)

class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer

class BusStopViewSet(viewsets.ModelViewSet):
    queryset = BusStop.objects.all()
    serializer_class = BusStopSerializer
    permission_classes = [AllowAny]  # السماح بالحذف بدون authentication

    def get_serializer_class(self):
        lite_mode = _is_truthy(self.request.query_params.get('lite')) or _is_truthy(self.request.query_params.get('map'))
        if self.action == 'list' and lite_mode:
            return BusStopLiteSerializer
        return BusStopSerializer

    def get_queryset(self):
        lite_mode = _is_truthy(self.request.query_params.get('lite')) or _is_truthy(self.request.query_params.get('map'))
        base_queryset = BusStop.objects.select_related('location')

        if lite_mode:
            return base_queryset

        return base_queryset.prefetch_related(
            Prefetch(
                'stop_lines',
                queryset=BusLineStop.objects.select_related('bus_line').order_by('bus_line__route_name', 'order')
            )
        )

    def list(self, request, *args, **kwargs):
        if _is_truthy(request.query_params.get('no_cache')):
            queryset = self.filter_queryset(self.get_queryset())
            limit = _parse_limit(request.query_params.get('limit'), 400, 2000)
            serializer = self.get_serializer(queryset[:limit], many=True)
            return Response(serializer.data)

        cache_key = _build_cache_key('bus-stops', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        queryset = self.filter_queryset(self.get_queryset())
        limit = _parse_limit(request.query_params.get('limit'), 400, 2000)
        serializer = self.get_serializer(queryset[:limit], many=True)
        response_data = serializer.data
        cache.set(cache_key, response_data, timeout=20)
        return Response(response_data)

    def create(self, request, *args, **kwargs):
        stop_name = request.data.get('stop_name')
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        route_id = request.data.get('route_id')
        
        if not all([stop_name, latitude, longitude]):
            return Response({'error': 'stop_name, latitude, and longitude are required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        location = Location.objects.create(latitude=latitude, longitude=longitude)
        bus_stop = BusStop.objects.create(stop_name=stop_name, location=location)
        
        # إذا تم تحديد خط، أضف المحطة إليه
        if route_id:
            try:
                bus_line = BusLine.objects.get(route_id=route_id)
                # احصل على آخر ترتيب + 1
                last_order = BusLineStop.objects.filter(bus_line=bus_line).aggregate(
                    max_order=models.Max('order')
                )['max_order'] or 0
                
                BusLineStop.objects.create(
                    bus_line=bus_line,
                    bus_stop=bus_stop,
                    order=last_order + 1,
                    estimated_minutes_from_start=(last_order + 1) * 5  # افتراضي: 5 دقائق بين المحطات
                )
            except BusLine.DoesNotExist:
                pass  # تجاهل إذا لم يوجد الخط
                
        serializer = self.get_serializer(bus_stop)
        _invalidate_busline_cache()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.stop_name = request.data.get('stop_name', instance.stop_name)
        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')
        route_id = request.data.get('route_id')
        
        if latitude and longitude:
            location = instance.location
            location.latitude = latitude
            location.longitude = longitude
            location.save()
            
        # تحديث ربط المحطة بالخط
        if route_id:
            try:
                # إزالة الروابط القديمة
                BusLineStop.objects.filter(bus_stop=instance).delete()
                
                # إضافة الرابط الجديد
                bus_line = BusLine.objects.get(route_id=route_id)
                last_order = BusLineStop.objects.filter(bus_line=bus_line).aggregate(
                    max_order=models.Max('order')
                )['max_order'] or 0
                
                BusLineStop.objects.create(
                    bus_line=bus_line,
                    bus_stop=instance,
                    order=last_order + 1,
                    estimated_minutes_from_start=(last_order + 1) * 5
                )
            except BusLine.DoesNotExist:
                pass
        elif route_id == '':
            # إزالة المحطة من جميع الخطوط إذا تم إرسال قيمة فارغة
            BusLineStop.objects.filter(bus_stop=instance).delete()
            
        instance.save()
        serializer = self.get_serializer(instance)
        _invalidate_busline_cache()
        return Response(serializer.data)
    
    def destroy(self, request, *args, **kwargs):
        """حذف محطة"""
        print(f"=== DELETE REQUEST RECEIVED ===")
        print(f"kwargs: {kwargs}")
        try:
            instance = self.get_object()
            stop_id = instance.stop_id
            print(f"Deleting stop: {stop_id} - {instance.stop_name}")
            
            # حذف العلاقات باستخدام Django ORM
            from django.db import transaction, connection
            with transaction.atomic():
                # حذف RouteSegment أولاً (باستخدام raw SQL لأن الموديل غير موجود)
                with connection.cursor() as cursor:
                    cursor.execute("DELETE FROM bus_tracking_routesegment WHERE from_stop_id = %s OR to_stop_id = %s", [stop_id, stop_id])
                    print(f"Deleted RouteSegment relations")
                
                # حذف BusLineStop
                deleted_relations = BusLineStop.objects.filter(bus_stop_id=stop_id).delete()
                print(f"Deleted BusLineStop: {deleted_relations}")
                
                # حذف BusStop
                deleted_stop = BusStop.objects.filter(stop_id=stop_id).delete()
                print(f"Deleted stop: {deleted_stop}")
            
            print("=== DELETE SUCCESS ===")
            _invalidate_busline_cache()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            import traceback
            error_msg = traceback.format_exc()
            print(f"=== DELETE ERROR ===")
            print(f"Error: {e}")
            print(f"Traceback: {error_msg}")
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class BusLineViewSet(viewsets.ModelViewSet):
    queryset = BusLine.objects.all()
    serializer_class = BusLineSerializer

    def get_queryset(self):
        queryset = BusLine.objects.all()
        if self.action in ('list', 'retrieve', 'stops_with_order', 'stops_with_eta'):
            return (
                queryset.annotate(stops_count=Count('line_stops', distinct=True))
                .prefetch_related(
                    Prefetch(
                        'line_stops',
                        queryset=BusLineStop.objects.select_related('bus_stop__location').order_by('order')
                    )
                )
            )
        return queryset

    def list(self, request, *args, **kwargs):
        if _is_truthy(request.query_params.get('no_cache')):
            return super().list(request, *args, **kwargs)

        cache_key = _build_cache_key('bus-lines', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        response = super().list(request, *args, **kwargs)
        cache.set(cache_key, response.data, timeout=15)
        return response

    def perform_create(self, serializer):
        serializer.save()
        _invalidate_busline_cache()

    def perform_update(self, serializer):
        serializer.save()
        _invalidate_busline_cache()

    def perform_destroy(self, instance):
        instance.delete()
        _invalidate_busline_cache()
    
    @action(detail=True, methods=['post'], url_path='add-stop')
    def add_stop(self, request, pk=None):
        bus_line = self.get_object()
        stop_id = request.data.get('stop_id')
        order = request.data.get('order')

        if not stop_id or order is None:
            return Response(
                {'detail': 'A stop_id and an order are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        bus_stop = get_object_or_404(BusStop, stop_id=stop_id)
        BusLineStop.objects.create(
            bus_line=bus_line,
            bus_stop=bus_stop,
            order=order
        )
        _invalidate_busline_cache()
        return Response({'status': 'stop added successfully'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='update-stops')
    def update_stops(self, request, pk=None):
        """
        Update all stops for a bus line - replaces existing stops with new ordered list.
        Expects: { "stops": [{"stop_id": 1}, {"stop_id": 2}, ...] }
        """
        bus_line = self.get_object()
        stops_data = request.data.get('stops', [])
        
        print(f"[update_stops] Route: {bus_line.route_name}, Received stops: {stops_data}")
        
        # Delete all existing stops for this line
        deleted_count = BusLineStop.objects.filter(bus_line=bus_line).delete()
        print(f"[update_stops] Deleted {deleted_count} existing stops")
        
        # Add new stops with order
        added_count = 0
        for index, stop_info in enumerate(stops_data):
            stop_id = stop_info.get('stop_id')
            print(f"[update_stops] Processing stop_id: {stop_id} (type: {type(stop_id)})")
            if stop_id:
                try:
                    # Convert to int if string
                    stop_id_int = int(stop_id) if isinstance(stop_id, str) else stop_id
                    bus_stop = BusStop.objects.get(stop_id=stop_id_int)
                    BusLineStop.objects.create(
                        bus_line=bus_line,
                        bus_stop=bus_stop,
                        order=index + 1
                    )
                    added_count += 1
                    print(f"[update_stops] Added stop: {bus_stop.stop_name} at order {index + 1}")
                except BusStop.DoesNotExist:
                    print(f"[update_stops] Stop not found: {stop_id}")
                    continue
                except Exception as e:
                    print(f"[update_stops] Error adding stop {stop_id}: {e}")
                    continue
        
        print(f"[update_stops] Total added: {added_count}")
        
        # Return updated route with stops
        _invalidate_busline_cache()
        serializer = self.get_serializer(bus_line)
        return Response({
            'status': 'stops updated successfully',
            'route': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def stops_with_order(self, request, pk=None):
        try:
            bus_line = self.get_object()
            prefetched_stops = getattr(bus_line, '_prefetched_objects_cache', {}).get('line_stops')
            if prefetched_stops is not None:
                bus_line_stops = sorted(prefetched_stops, key=lambda stop: stop.order)
            else:
                bus_line_stops = BusLineStop.objects.filter(bus_line=bus_line).select_related('bus_stop__location').order_by('order')
            serializer = BusStopWithOrderSerializer(bus_line_stops, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except BusLine.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'], url_path='stops-with-eta')
    def stops_with_eta(self, request, pk=None):
        """
        Returns ordered stops for the route including ETA for a specific bus passed via ?bus_id=.
        If bus_id is missing or invalid, returns stops without ETA info.
        """
        bus_line = self.get_object()

        stops = _ordered_stops_for_line(bus_line)
        if not stops:
            return Response({'stops': [], 'eta_source': None}, status=status.HTTP_200_OK)

        bus_id = request.query_params.get('bus_id')
        if not bus_id:
            data = [
                {
                    'stop_id': s.bus_stop.stop_id,
                    'stop_name': s.bus_stop.stop_name,
                    'order': s.order,
                    'eta_seconds': None
                }
                for s in stops
            ]
            return Response({'stops': data, 'eta_source': None}, status=status.HTTP_200_OK)

        try:
            bus_id_clean = _ensure_safe_input(bus_id, 'bus_id')
        except ValidationError as exc:
            return Response({'detail': 'معرّف الحافلة غير صالح.', 'errors': exc.detail}, status=status.HTTP_400_BAD_REQUEST)

        if not bus_id_clean or not bus_id_clean.isdigit():
            return Response({'detail': 'bus_id يجب أن يكون رقمًا صحيحًا.'}, status=status.HTTP_400_BAD_REQUEST)

        bus = get_object_or_404(Bus, pk=int(bus_id_clean))
        if bus.bus_line_id != bus_line.route_id or not bus.current_location:
            data = [
                {
                    'stop_id': s.bus_stop.stop_id,
                    'stop_name': s.bus_stop.stop_name,
                    'order': s.order,
                    'eta_seconds': None
                }
                for s in stops
            ]
            return Response({'stops': data, 'eta_source': 'bus_mismatch_or_no_location'}, status=status.HTTP_200_OK)

        arrival_threshold_km = 0.1
        speed_kmh = _latest_speed_kmh(bus)
        lat = bus.current_location.latitude
        lon = bus.current_location.longitude
        start_idx, cum_dists_km = _compute_cumulative_distances_from_point(lat, lon, stops, arrival_threshold_km)

        def hours_to_seconds(h: float) -> int:
            return int(h * 3600)

        # Prepare baseline list with None ETAs
        data = [
            {
                'stop_id': s.bus_stop.stop_id,
                'stop_name': s.bus_stop.stop_name,
                'order': s.order,
                'eta_seconds': None
            }
            for s in stops
        ]

        # Fill ETA from start_idx onward
        for i, dist_km in enumerate(cum_dists_km):
            idx = start_idx + i
            if 0 <= idx < len(data):
                eta_seconds = hours_to_seconds(dist_km / speed_kmh) if speed_kmh > 0 else None
                data[idx]['eta_seconds'] = eta_seconds
                data[idx]['eta_minutes'] = eta_seconds / 60 if eta_seconds is not None else None

        return Response({
            'stops': data,
            'eta_source': 'latest_speed_log',
            'speed_kmh': speed_kmh,
            'arrival_threshold_km': arrival_threshold_km,
            'start_index': start_idx
        }, status=status.HTTP_200_OK)

class BusViewSet(viewsets.ModelViewSet):
    queryset = Bus.objects.all()
    serializer_class = BusSerializer

    def get_queryset(self):
        """
        Optimize common bus queries for API list/active endpoints.
        """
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
        limit = _parse_limit(request.query_params.get('limit'), 250, 1500)
        return queryset[:limit]

    def list(self, request, *args, **kwargs):
        if _is_truthy(request.query_params.get('no_cache')):
            serializer = self.get_serializer(self._limited_queryset(request), many=True)
            return Response(serializer.data)

        cache_key = _build_cache_key('buses', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        serializer = self.get_serializer(self._limited_queryset(request), many=True)
        response_data = serializer.data
        cache.set(cache_key, response_data, timeout=8)
        return Response(response_data)
    
    def perform_create(self, serializer):
        """Handle empty qr_code_value to avoid unique constraint violation in SQL Server"""
        qr_code = serializer.validated_data.get('qr_code_value')
        if qr_code == '':
            serializer.validated_data['qr_code_value'] = None
        serializer.save()
        _invalidate_bus_cache()
        _invalidate_driver_cache()
    
    def perform_update(self, serializer):
        """Handle empty qr_code_value to avoid unique constraint violation in SQL Server"""
        qr_code = serializer.validated_data.get('qr_code_value')
        if qr_code == '':
            serializer.validated_data['qr_code_value'] = None
        serializer.save()
        _invalidate_bus_cache()
        _invalidate_driver_cache()

    def perform_destroy(self, instance):
        instance.delete()
        _invalidate_bus_cache()
        _invalidate_driver_cache()

    @action(detail=False, methods=['get'], url_path='active')
    def active_buses(self, request):
        """
        إرجاع الباصات النشطة فقط - التي أرسل تطبيق السائق موقعها خلال آخر 5 دقائق
        Returns only active buses - those with location updates in last 5 minutes
        """
        if not _is_truthy(request.query_params.get('no_cache')):
            cache_key = _build_cache_key('buses', request)
            cached_response = cache.get(cache_key)
            if cached_response is not None:
                return Response(cached_response)

        from datetime import timedelta
        time_threshold = timezone.now() - timedelta(minutes=5)
        
        # Get buses that have recent location logs
        active_bus_ids = BusLocationLog.objects.filter(
            timestamp__gte=time_threshold
        ).values_list('bus_id', flat=True).distinct()

        limit = _parse_limit(request.query_params.get('limit'), 160, 800)
        active_buses = (
            self.get_queryset()
            .filter(bus_id__in=active_bus_ids)
            .order_by('-last_update', 'bus_id')[:limit]
        )
        serializer = self.get_serializer(active_buses, many=True)

        response_data = serializer.data
        if not _is_truthy(request.query_params.get('no_cache')):
            cache.set(cache_key, response_data, timeout=5)

        return Response(response_data)

    @action(
        detail=True,
        methods=['post'],
        url_path='update-location',
        authentication_classes=[],
        permission_classes=[AllowAny],
    )
    def update_location(self, request, pk=None):
        bus = self.get_object()
        driver_token = _extract_driver_token(request)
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
            return Response(
                {'error': 'رمز المصادقة غير صالح.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )


        device_id_raw = request.headers.get('X-Device-Id')
        if not device_id_raw:
            return Response(
                {'error': 'X-Device-Id header مطلوبة للمصادقة.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            device_id = _ensure_safe_input(device_id_raw, 'device_id')
        except ValidationError as exc:
            return Response(
                {'error': 'قيمة X-Device-Id غير صالحة.', 'details': exc.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not device_id:
            return Response(
                {'error': 'X-Device-Id header مطلوبة للمصادقة.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if access_key.device_identifier and access_key.device_identifier != device_id:
            return Response(
                {'error': 'تم تفعيل هذا الحساب على جهاز مختلف.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if access_key.driver.assigned_bus_id != bus.bus_id:
            return Response(
                {'error': 'لا يمكن تحديث موقع حافلة غير مرتبطة بالسائق.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        access_key.touch_login(device_id=device_id)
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

        # Fetch stops once for all calculations (snapping, ETA, off-route checks) to avoid DB queries duplication
        ordered_stops = []
        if bus.bus_line:
            ordered_stops = _ordered_stops_for_line(bus.bus_line)

        # Route Snapping (Map Matching)
        final_lat = lat
        final_lon = lon
        is_snapped = False
        
        try:
            if ordered_stops and len(ordered_stops) >= 2:
                prev_idx, next_idx, segment_distance = _find_bus_position_on_route(
                    lat, lon, ordered_stops
                )
                
                # Snapping threshold: 200 meters (0.2 km)
                SNAPPING_THRESHOLD_KM = 0.2
                
                if segment_distance < SNAPPING_THRESHOLD_KM:
                    stop_a = ordered_stops[prev_idx]
                    stop_b = ordered_stops[next_idx]
                    
                    if (stop_a.bus_stop and stop_a.bus_stop.location and 
                        stop_b.bus_stop and stop_b.bus_stop.location):
                        
                        snapped_lat, snapped_lon, _ = _snap_point_to_segment(
                            lat, lon,
                            stop_a.bus_stop.location.latitude, stop_a.bus_stop.location.longitude,
                            stop_b.bus_stop.location.latitude, stop_b.bus_stop.location.longitude
                        )
                        final_lat = snapped_lat
                        final_lon = snapped_lon
                        is_snapped = True
                        print(f"[Snapping] Bus {bus.license_plate} snapped from ({lat}, {lon}) to ({final_lat}, {final_lon}) (dist: {segment_distance*1000:.1f}m)")
        except Exception as snap_err:
            print(f"[Snapping] Error executing route snapping: {snap_err}")

        # Database creation:
        # Save snapped location for current display, but keep raw GPS in the history log
        if is_snapped:
            current_location_obj = Location.objects.create(latitude=final_lat, longitude=final_lon)
            raw_location_obj = Location.objects.create(latitude=lat, longitude=lon)
        else:
            current_location_obj = Location.objects.create(latitude=lat, longitude=lon)
            raw_location_obj = current_location_obj
            
        bus.current_location = current_location_obj
        bus.save()
        
        BusLocationLog.objects.create(
            bus=bus, location=raw_location_obj, speed=speed, timestamp=timezone.now()
        )
        
        # Broadcast the location update via WebSocket (using snapped coordinates)
        try:
            channel_layer = get_channel_layer()
            if channel_layer:
                print(f"[WebSocket] Broadcasting location update for bus {bus.bus_id}: lat={final_lat}, lon={final_lon} (snapped={is_snapped})")
                line_id = bus.bus_line.route_id if bus.bus_line else None
                line_name = bus.bus_line.route_name if bus.bus_line else None

                # Build ETA payload so the user app receives real-time stop ETAs via WebSocket
                eta_payload = None
                try:
                    if ordered_stops:
                        arrival_threshold_km = 0.1
                        speed_kmh = _latest_speed_kmh(bus)

                        try:
                            if speed is not None:
                                speed_kmh = max(float(speed), 0.0)
                        except (TypeError, ValueError):
                            pass

                        start_idx, cum_dists_km = _compute_cumulative_distances_from_point(
                            final_lat,
                            final_lon,
                            ordered_stops,
                            arrival_threshold_km,
                        )

                        if start_idx < len(ordered_stops) and cum_dists_km:
                            eta_list: list[dict] = []

                            def _hours_to_seconds(hours: float) -> int:
                                return int(hours * 3600)

                            for i, dist_km in enumerate(cum_dists_km):
                                stop = ordered_stops[start_idx + i]
                                eta_seconds = _hours_to_seconds(dist_km / speed_kmh) if speed_kmh > 0 else None
                                eta_minutes = (eta_seconds / 60) if eta_seconds is not None else None
                                eta_list.append(
                                    {
                                        'stop_id': stop.bus_stop.stop_id,
                                        'stop_name': stop.bus_stop.stop_name,
                                        'order': stop.order,
                                        'eta_seconds': eta_seconds,
                                        'eta_minutes': eta_minutes,
                                    }
                                )

                            next_stop = ordered_stops[start_idx]
                            next_eta_seconds = eta_list[0]['eta_seconds'] if eta_list else None
                            next_eta_minutes = eta_list[0]['eta_minutes'] if eta_list else None

                            # --- n8n Webhook Integration ---
                            # Check if the bus has just arrived at a stop
                            # We can derive this if start_idx > nearest_idx, or just check distance to the previous stop
                            nearest_idx = (start_idx - 1) % len(ordered_stops) if start_idx > 0 else 0
                            last_stop = ordered_stops[nearest_idx]
                            
                            dist_to_last = haversine(
                                final_lat, final_lon, last_stop.bus_stop.location.latitude, last_stop.bus_stop.location.longitude
                            )
                            # If the bus is VERY close to a stop (e.g., 50 meters), consider it arrived
                            if dist_to_last <= 0.05:  
                                def trigger_n8n_webhook(bus_id, stop_id, stop_name):
                                    try:
                                        # We use a dummy estimated_arrival for demonstration, simulating an ETA calculated 5 minutes ago
                                        eta_time = timezone.now() - datetime.timedelta(minutes=5)
                                        payload = {
                                            "bus_id": str(bus_id),
                                            "station_id": str(stop_id),
                                            "station_name": stop_name,
                                            "estimated_arrival": eta_time.isoformat(),
                                            "actual_arrival": timezone.now().isoformat()
                                        }
                                        requests.post('http://localhost:5678/webhook/eta-analytics', json=payload, timeout=2)
                                    except Exception as e:
                                        print(f"[n8n Webhook] Error: {e}")
                                        
                                threading.Thread(
                                    target=trigger_n8n_webhook, 
                                    args=(bus.bus_id, last_stop.bus_stop.stop_id, last_stop.bus_stop.stop_name)
                                ).start()
                            # -------------------------------

                            eta_payload = {
                                'speed_kmh': speed_kmh,
                                'arrival_threshold_km': arrival_threshold_km,
                                'next_stop': {
                                    'stop_id': next_stop.bus_stop.stop_id,
                                    'stop_name': next_stop.bus_stop.stop_name,
                                    'order': next_stop.order,
                                },
                                'eta_to_next_stop_seconds': next_eta_seconds,
                                'eta_to_next_stop_minutes': next_eta_minutes,
                                'eta_to_each_stop': eta_list,
                            }
                except Exception as calc_err:
                    # Non-fatal: keep broadcasting even if ETA calculation fails
                    print(f"[WebSocket] ETA calculation error for bus {bus.bus_id}: {calc_err}")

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
                        }
                    }
                )
                print(f"[WebSocket] Broadcast completed for bus {bus.bus_id}")
        except Exception as e:
            # Log the error but don't fail the request
            print(f"WebSocket broadcast error: {e}")
        
        # Check if bus is off route - using segment-based detection (respects stop order)
        try:
            if ordered_stops and len(ordered_stops) >= 2:
                # Find the bus position on the route (which segment it's on)
                prev_idx, next_idx, segment_distance = _find_bus_position_on_route(
                    lat, lon, ordered_stops
                )
                
                # ALERT_DISTANCE_THRESHOLD_KM = distance from the route segment
                ALERT_DISTANCE_THRESHOLD_KM = 0.2  # 200 meters from the route path (matches snapping threshold)
                
                if segment_distance > ALERT_DISTANCE_THRESHOLD_KM:
                    # Bus is off route
                    prev_stop_name = ordered_stops[prev_idx].bus_stop.stop_name if prev_idx >= 0 else "بداية الخط"
                    next_stop_name = ordered_stops[next_idx].bus_stop.stop_name if next_idx < len(ordered_stops) else "نهاية الخط"
                    
                    Alert.objects.update_or_create(
                        bus=bus,
                        alert_type='OFF_ROUTE',
                        is_resolved=False,
                        defaults={
                            'message': f'الباص {bus.license_plate} خارج المسار! المسافة: {segment_distance:.2f} كم. كان يجب أن يكون بين محطة "{prev_stop_name}" ومحطة "{next_stop_name}".',
                            'timestamp': timezone.now()
                        }
                    )
                    print(f"[Alert] Bus {bus.license_plate} is OFF_ROUTE. Distance from segment: {segment_distance:.2f} km")
                else:
                    # Bus is on route - resolve any active off-route alerts
                    active_off_route_alerts = Alert.objects.filter(
                        bus=bus, 
                        alert_type='OFF_ROUTE', 
                        is_resolved=False
                    )
                    if active_off_route_alerts.exists():
                        active_off_route_alerts.update(is_resolved=True)
                        print(f"[Alert] Bus {bus.license_plate} back on route. Alerts resolved.")
            elif len(ordered_stops) == 1:
                # Single stop - just check distance to that stop
                single_stop = ordered_stops[0]
                if single_stop.bus_stop and single_stop.bus_stop.location:
                    distance = haversine(
                        lat, lon, 
                        single_stop.bus_stop.location.latitude, 
                        single_stop.bus_stop.location.longitude
                    )
                    ALERT_DISTANCE_THRESHOLD_KM = 0.2
                    if distance > ALERT_DISTANCE_THRESHOLD_KM:
                        Alert.objects.update_or_create(
                            bus=bus,
                            alert_type='OFF_ROUTE',
                            is_resolved=False,
                            defaults={
                                'message': f'الباص {bus.license_plate} بعيد عن المحطة الوحيدة "{single_stop.bus_stop.stop_name}" بمسافة {distance:.2f} كم.',
                                'timestamp': timezone.now()
                            }
                        )
                    else:
                        Alert.objects.filter(
                            bus=bus, 
                            alert_type='OFF_ROUTE', 
                            is_resolved=False
                        ).update(is_resolved=True)
        except Exception as e:
            # Log the error but don't fail the request
            print(f"Alert checking error: {e}")
        
        return Response({'status': f'Location updated for bus {bus.license_plate}'})

    @action(detail=True, methods=['get'], url_path='eta')
    def eta(self, request, pk=None):
        """
        Returns ETA information for the bus to its next and subsequent stops on the assigned route.
        Response shape:
        {
          "speed_kmh": float,
          "arrival_threshold_km": float,
          "next_stop": { stop_id, stop_name, order } | null,
          "eta_to_next_stop_seconds": int | null,
          "eta_to_each_stop": [ { stop_id, stop_name, order, eta_seconds } ]
        }
        """
        bus = self.get_object()
        if not bus.bus_line:
            return Response({
                'detail': 'Bus is not assigned to a route.',
                'speed_kmh': None,
                'arrival_threshold_km': None,
                'next_stop': None,
                'eta_to_next_stop_seconds': None,
                'eta_to_each_stop': []
            }, status=status.HTTP_200_OK)

        if not bus.current_location:
            return Response({
                'detail': 'Bus has no current location.',
                'speed_kmh': None,
                'arrival_threshold_km': None,
                'next_stop': None,
                'eta_to_next_stop_seconds': None,
                'eta_to_each_stop': []
            }, status=status.HTTP_200_OK)

        stops = _ordered_stops_for_line(bus.bus_line)
        if not stops:
            return Response({
                'detail': 'Route has no stops.',
                'speed_kmh': None,
                'arrival_threshold_km': None,
                'next_stop': None,
                'eta_to_next_stop_seconds': None,
                'eta_to_each_stop': []
            }, status=status.HTTP_200_OK)

        arrival_threshold_km = 0.1
        speed_kmh = _latest_speed_kmh(bus)

        lat = bus.current_location.latitude
        lon = bus.current_location.longitude

        start_idx, cum_dists_km = _compute_cumulative_distances_from_point(lat, lon, stops, arrival_threshold_km)

        if start_idx >= len(stops) or not cum_dists_km:
            # Either at/after last stop
            return Response({
                'detail': 'Bus is at the last stop or beyond route end.',
                'speed_kmh': speed_kmh,
                'arrival_threshold_km': arrival_threshold_km,
                'next_stop': None,
                'eta_to_next_stop_seconds': None,
                'eta_to_each_stop': []
            }, status=status.HTTP_200_OK)

        def hours_to_seconds(h: float) -> int:
            return int(h * 3600)

        # Build ETA list in circular route order
        eta_list = []
        for i, dist_km in enumerate(cum_dists_km):
            stop_idx = (start_idx + i) % len(stops)
            stop = stops[stop_idx]
            eta_seconds = hours_to_seconds(dist_km / speed_kmh) if speed_kmh > 0 else None
            eta_minutes = eta_seconds / 60 if eta_seconds is not None else None
            eta_list.append({
                'stop_id': stop.bus_stop.stop_id,
                'stop_name': stop.bus_stop.stop_name,
                'order': stop.order,
                'eta_seconds': eta_seconds,
                'eta_minutes': eta_minutes
            })

        next_stop = stops[start_idx]
        next_eta_seconds = eta_list[0]['eta_seconds'] if eta_list else None
        next_eta_minutes = eta_list[0]['eta_minutes'] if eta_list else None

        return Response({
            'speed_kmh': speed_kmh,
            'arrival_threshold_km': arrival_threshold_km,
            'next_stop': {
                'stop_id': next_stop.bus_stop.stop_id,
                'stop_name': next_stop.bus_stop.stop_name,
                'order': next_stop.order
            },
            'eta_to_next_stop_seconds': next_eta_seconds,
            'eta_to_next_stop_minutes': next_eta_minutes,
            'eta_to_each_stop': eta_list
        }, status=status.HTTP_200_OK)

class BusLocationLogViewSet(viewsets.ModelViewSet):
    queryset = BusLocationLog.objects.all()
    serializer_class = BusLocationLogSerializer

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer

    def get_queryset(self):
        queryset = Alert.objects.select_related('bus').order_by('-timestamp')
        if _is_truthy(self.request.query_params.get('active_only')):
            queryset = queryset.filter(is_resolved=False)
        return queryset

    def get_serializer_class(self):
        compact = _is_truthy(self.request.query_params.get('compact')) or _is_truthy(
            self.request.query_params.get('active_only')
        )
        if self.action == 'list' and compact:
            return AlertListSerializer
        return AlertSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        limit = _parse_limit(request.query_params.get('limit'), 100, 500)

        if _is_truthy(request.query_params.get('no_cache')):
            serializer = self.get_serializer(queryset[:limit], many=True)
            return Response(serializer.data)

        cache_key = _build_cache_key('alerts', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        serializer = self.get_serializer(queryset[:limit], many=True)
        response_data = serializer.data
        cache.set(cache_key, response_data, timeout=5)
        return Response(response_data)

class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.select_related('access_key', 'assigned_bus').all()
    serializer_class = DriverSerializer

    def get_queryset(self):
        latest_activity = BusLocationLog.objects.filter(
            bus_id=OuterRef('assigned_bus_id')
        ).order_by('-timestamp')

        return (
            Driver.objects.select_related('access_key', 'assigned_bus__bus_line')
            .annotate(last_activity_ts=Subquery(latest_activity.values('timestamp')[:1]))
        )

    def list(self, request, *args, **kwargs):
        if _is_truthy(request.query_params.get('no_cache')):
            return super().list(request, *args, **kwargs)

        cache_key = _build_cache_key('drivers', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        response = super().list(request, *args, **kwargs)
        cache.set(cache_key, response.data, timeout=6)
        return response

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        driver = serializer.save()
        DriverAccessKey.issue_for_driver(driver)
        headers = self.get_success_headers(serializer.data)
        _invalidate_driver_cache()
        _invalidate_bus_cache()
        return Response(self.get_serializer(driver).data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        driver = serializer.save()
        _invalidate_driver_cache()
        _invalidate_bus_cache()
        return Response(self.get_serializer(driver).data)

    def destroy(self, request, *args, **kwargs):
        response = super().destroy(request, *args, **kwargs)
        _invalidate_driver_cache()
        _invalidate_bus_cache()
        return response

    @action(detail=True, methods=['post'], url_path='issue-access-code')
    def issue_access_code(self, request, pk=None):
        driver = self.get_object()
        access_key = DriverAccessKey.issue_for_driver(driver)
        _invalidate_driver_cache()
        return Response({
            'access_code': access_key.access_code,
            'driver_id': driver.driver_id,
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='regenerate-access-code')
    def regenerate_access_code(self, request, pk=None):
        """
        إعادة توليد الرمز الرباعي للسائق.
        يُلغي الرمز القديم ويُنشئ رمزاً جديداً.
        يُعيد تعيين ربط الجهاز لإجبار السائق على تسجيل الدخول مجدداً.
        
        POST /api/drivers/{id}/regenerate-access-code/
        
        Response:
        {
            "success": true,
            "driver_id": 1,
            "driver_name": "أحمد محمد",
            "new_access_code": "4829",
            "old_code_invalidated": true,
            "device_reset": true,
            "regenerated_at": "2025-12-17T10:30:00Z"
        }
        """
        driver = self.get_object()
        
        # تحقق من وجود مفتاح الوصول
        if not hasattr(driver, 'access_key'):
            # إنشاء مفتاح جديد إذا لم يكن موجوداً
            access_key = DriverAccessKey.issue_for_driver(driver)
            return Response({
                'success': True,
                'driver_id': driver.driver_id,
                'driver_name': driver.driver_name,
                'new_access_code': access_key.access_code,
                'old_code_invalidated': False,
                'device_reset': False,
                'regenerated_at': access_key.created_at.isoformat(),
                'message': 'تم إنشاء رمز جديد للسائق'
            }, status=status.HTTP_200_OK)
        
        # إعادة توليد الرمز
        access_key = driver.access_key
        old_code = access_key.access_code
        
        try:
            new_code = access_key.regenerate_code()
        except ValueError as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        _invalidate_driver_cache()
        
        return Response({
            'success': True,
            'driver_id': driver.driver_id,
            'driver_name': driver.driver_name,
            'new_access_code': new_code,
            'old_code_invalidated': True,
            'device_reset': True,
            'regenerated_at': access_key.rotated_at.isoformat(),
            'message': f'تم تغيير الرمز بنجاح. الرمز القديم ({old_code}) لم يعد صالحاً.'
        }, status=status.HTTP_200_OK)

    

# --- NEW VIEW FOR DELETING A BUS LINE STOP ---
@api_view(['DELETE'])
def bus_line_stop_detail_view(request, pk):
    """
    Handles deleting a specific BusLineStop entry.
    """
    try:
        # Find the specific stop relationship entry by its primary key (pk)
        bus_line_stop = BusLineStop.objects.get(pk=pk)
    except BusLineStop.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'DELETE':
        bus_line_stop.delete()
        _invalidate_busline_cache()
        # A 204 response means success but no content to return
        return Response(status=status.HTTP_204_NO_CONTENT)


# ============================================
# COMPLAINTS API - نظام الشكاوي
# ============================================

class ComplaintViewSet(viewsets.ModelViewSet):
    """
    ViewSet for handling user complaints.
    نظام إدارة شكاوي المستخدمين
    
    - GET /api/complaints/ - قائمة الشكاوي (للمشرفين)
    - POST /api/complaints/ - تقديم شكوى جديدة (للمستخدمين)
    - GET /api/complaints/{id}/ - تفاصيل شكوى
    - PATCH /api/complaints/{id}/ - تحديث حالة الشكوى (للمشرفين)
    """
    queryset = Complaint.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ComplaintCreateSerializer
        return ComplaintSerializer
    
    def create(self, request, *args, **kwargs):
        """
        تقديم شكوى جديدة
        Submit a new complaint
        """
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            complaint = serializer.save()
            # Return full complaint details
            response_serializer = ComplaintSerializer(complaint)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """
        الحصول على الشكاوي المعلقة فقط
        Get only pending complaints
        """
        pending_complaints = Complaint.objects.filter(status='PENDING')
        serializer = ComplaintSerializer(pending_complaints, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """
        تحديد الشكوى كمحلولة
        Mark complaint as resolved
        """
        complaint = self.get_object()
        complaint.status = 'RESOLVED'
        complaint.admin_notes = request.data.get('admin_notes', complaint.admin_notes)
        complaint.save()
        serializer = ComplaintSerializer(complaint)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """
        رفض الشكوى
        Reject the complaint
        """
        complaint = self.get_object()
        complaint.status = 'REJECTED'
        complaint.admin_notes = request.data.get('admin_notes', complaint.admin_notes)
        complaint.save()
        serializer = ComplaintSerializer(complaint)
        return Response(serializer.data)


@api_view(['POST'])
def submit_complaint(request):
    """
    Simple endpoint for submitting complaints (no authentication required).
    نقطة نهاية بسيطة لتقديم الشكاوي بدون مصادقة
    """
    serializer = ComplaintCreateSerializer(data=request.data)
    if serializer.is_valid():
        complaint = serializer.save()
        return Response({
            'success': True,
            'message': 'تم استلام شكواك بنجاح',
            'complaint_id': complaint.complaint_id
        }, status=status.HTTP_201_CREATED)
    return Response({
        'success': False,
        'errors': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)


# ============================================
# n8n Integration Endpoints
# ============================================

@api_view(['POST'])
@permission_classes([AllowAny])
def n8n_predictions_webhook(request):
    """
    n8n Webhook - استقبال التنبؤات من AI
    Receives AI predictions from n8n workflow about bus distribution
    """
    try:
        data = request.data
        predictions = data.get('recommendations', [])
        
        # طباعة التنبؤات في Console
        print("=" * 60)
        print("📊 تنبؤات AI وصلت من n8n:")
        print(f"⏰ الوقت: {data.get('timestamp', 'غير محدد')}")
        
        for pred in predictions:
            route_name = pred.get('route_name', 'غير محدد')
            current = pred.get('current_buses', 0)
            recommended = pred.get('recommended_buses', 0)
            priority = pred.get('priority', 'normal')
            reason = pred.get('reason', 'غير محدد')
            
            print(f"🚌 {route_name}: {current} → {recommended} باصات (أولوية: {priority})")
            print(f"   السبب: {reason}")
        
        print("=" * 60)
        
        return Response({
            'status': 'success',
            'message': 'تم استقبال التنبؤات بنجاح',
            'received_predictions': len(predictions),
            'timestamp': data.get('timestamp')
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"❌ خطأ في استقبال تنبؤات n8n: {str(e)}")
        return Response({
            'status': 'error',
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def send_driver_notification(request):
    """
    إرسال إشعار لسائق معين
    Send notification to a specific driver via WebSocket
    """
    try:
        driver_id = request.data.get('driver_id')
        message = request.data.get('message')
        route_id = request.data.get('route_id')
        
        if not driver_id or not message:
            return Response({
                'status': 'error',
                'message': 'driver_id و message مطلوبان'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        print(f"📢 إشعار للسائق {driver_id}: {message}")
        
        # TODO: إرسال عبر WebSocket (يحتاج تفعيل channels)
        # channel_layer = get_channel_layer()
        # async_to_sync(channel_layer.group_send)(
        #     f'driver_{driver_id}',
        #     {
        #         'type': 'send_notification',
        #         'message': message,
        #         'route_id': route_id
        #     }
        # )
        
        return Response({
            'status': 'success',
            'message': 'تم إرسال الإشعار بنجاح',
            'driver_id': driver_id
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"❌ خطأ في إرسال الإشعار: {str(e)}")
        return Response({
            'status': 'error',
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def emergency_dispatch(request):
    """
    نشر باص طوارئ لخط مزدحم
    Emergency dispatch - send available bus to crowded route
    """
    try:
        route_id = request.data.get('route_id')
        reason = request.data.get('reason', 'ازدحام غير متوقع')
        
        if not route_id:
            return Response({
                'status': 'error',
                'message': 'route_id مطلوب'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        print(f"🚨 طلب طوارئ: نشر باص للخط {route_id}")
        print(f"   السبب: {reason}")
        
        # البحث عن باصات متاحة (باصات لها سائق لكن غير مكلفة بخط)
        available_buses = Bus.objects.filter(
            driver__isnull=False,
            bus_line__isnull=True
        )[:1]
        
        if available_buses.exists():
            bus = available_buses.first()
            
            # كلف الباص بالخط
            try:
                route_id_int = int(route_id)
                bus.bus_line_id = route_id_int
                bus.save()
                
                print(f"✅ تم نشر الباص {bus.license_plate or bus.bus_id} للخط {route_id}")
                
                return Response({
                    'status': 'bus_dispatched',
                    'message': 'تم نشر باص طوارئ بنجاح',
                    'bus_id': bus.bus_id,
                    'bus_number': bus.license_plate,
                    'route_id': route_id
                }, status=status.HTTP_200_OK)
                
            except (ValueError, BusLine.DoesNotExist):
                return Response({
                    'status': 'error',
                    'message': 'رقم الخط غير صحيح'
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            print("⚠️ لا توجد باصات متاحة للطوارئ")
            return Response({
                'status': 'no_available_buses',
                'message': 'لا توجد باصات متاحة حالياً'
            }, status=status.HTTP_404_NOT_FOUND)
            
    except Exception as e:
        print(f"❌ خطأ في نشر طوارئ: {str(e)}")
        return Response({
            'status': 'error',
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def apply_daily_allocations(request):
    """
    Apply daily allocations from n8n by assigning buses to routes.
    Expected payload: { allocations: [{route_id, allocated_buses, rationale?}], ... }
    """
    data = request.data or {}
    allocations = data.get('allocations') or []

    if not isinstance(allocations, list) or not allocations:
        return Response(
            {'status': 'error', 'message': 'allocations مطلوبة ويجب أن تكون قائمة.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    targets = {}
    for item in allocations:
        if not isinstance(item, dict):
            return Response(
                {'status': 'error', 'message': 'كل عنصر في allocations يجب أن يكون كائن.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        route_id_raw = item.get('route_id')
        allocated_raw = item.get('allocated_buses')
        try:
            route_id = int(route_id_raw)
            allocated = int(allocated_raw)
        except (TypeError, ValueError):
            return Response(
                {'status': 'error', 'message': 'route_id و allocated_buses يجب أن يكونا أرقامًا صحيحة.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if allocated < 0:
            return Response(
                {'status': 'error', 'message': 'allocated_buses لا يمكن أن يكون سالبًا.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        targets[route_id] = allocated

    route_ids = list(targets.keys())
    existing_routes = set(BusLine.objects.filter(route_id__in=route_ids).values_list('route_id', flat=True))
    missing_routes = sorted(set(route_ids) - existing_routes)
    if missing_routes:
        for route_id in missing_routes:
            targets.pop(route_id, None)
        route_ids = list(targets.keys())
        if not route_ids:
            return Response(
                {'status': 'error', 'message': 'route_id غير موجودة.', 'missing_routes': missing_routes},
                status=status.HTTP_400_BAD_REQUEST,
            )

    buses = list(Bus.objects.select_related('bus_line').order_by('bus_id'))
    total_buses = len(buses)
    if total_buses == 0:
        return Response(
            {'status': 'error', 'message': 'لا توجد باصات متاحة للتوزيع.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    minimum_allocated = math.ceil(total_buses * 0.9)
    requested_total = sum(targets.values())
    if requested_total < minimum_allocated:
        deficit = minimum_allocated - requested_total
        weights = {rid: max(1, targets[rid]) for rid in route_ids}
        weight_total = sum(weights.values())
        extras = {rid: (deficit * weights[rid]) // weight_total for rid in route_ids}

        remaining = deficit - sum(extras.values())
        for rid in sorted(route_ids, key=lambda x: weights[x], reverse=True):
            if remaining <= 0:
                break
            extras[rid] += 1
            remaining -= 1

        for rid, extra in extras.items():
            targets[rid] += extra

    current_by_route = {route_id: [] for route_id in route_ids}
    pool = []

    for bus in buses:
        if bus.bus_line_id in targets:
            current_by_route[bus.bus_line_id].append(bus)
        else:
            pool.append(bus)

    desired_assignments = {}
    summary = {}

    # Free surplus buses from over-allocated routes
    for route_id in route_ids:
        desired = targets[route_id]
        assigned = current_by_route.get(route_id, [])
        keep = assigned[:desired]
        surplus = assigned[desired:]

        for bus in keep:
            desired_assignments[bus.bus_id] = route_id

        if surplus:
            pool.extend(surplus)

        summary[route_id] = {
            'requested': desired,
            'kept': len(keep),
            'assigned_from_pool': 0,
        }

    # Fill shortages from pool
    for route_id in route_ids:
        desired = targets[route_id]
        current_count = sum(1 for v in desired_assignments.values() if v == route_id)
        shortage = desired - current_count

        if shortage <= 0:
            continue

        if len(pool) < shortage:
            return Response(
                {
                    'status': 'error',
                    'message': 'عدد الباصات المتاحة أقل من المطلوب للتوزيع.',
                    'available_buses': total_buses,
                    'required_buses': sum(targets.values()),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        selected = pool[:shortage]
        pool = pool[shortage:]
        for bus in selected:
            desired_assignments[bus.bus_id] = route_id

        summary[route_id]['assigned_from_pool'] = len(selected)

    # Remaining pool buses become unassigned
    for bus in pool:
        desired_assignments[bus.bus_id] = None

    to_update = []
    for bus in buses:
        new_route_id = desired_assignments.get(bus.bus_id, bus.bus_line_id)
        if bus.bus_line_id != new_route_id:
            bus.bus_line_id = new_route_id
            to_update.append(bus)

    with transaction.atomic():
        if to_update:
            Bus.objects.bulk_update(to_update, ['bus_line'])

    _invalidate_bus_cache()
    _invalidate_driver_cache()

    return Response(
        {
            'status': 'success',
            'updated_buses': len(to_update),
            'total_buses': total_buses,
            'unassigned_buses': sum(1 for v in desired_assignments.values() if v is None),
            'allocations_summary': summary,
            'ignored_routes': missing_routes,
        },
        status=status.HTTP_200_OK,
    )