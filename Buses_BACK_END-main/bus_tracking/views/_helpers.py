# bus_tracking/views/_helpers.py
"""
Pure helper functions shared across all view modules.
No Django views here – only reusable, side-effect-free logic.
"""

import hashlib
import math
import re
import logging
from typing import List, Optional, Tuple

from django.core.cache import cache
from rest_framework.exceptions import ValidationError

from ..models import Bus, BusLine, BusLineStop, BusLocationLog, Location

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Input sanitisation
# ---------------------------------------------------------------------------

SQL_SUSPICIOUS_PATTERN = re.compile(
    r"(--|;|/\*|\*/|\bunion\b|\bdrop\b|\binsert\b|\bdelete\b|\bupdate\b|\bxp_)",
    re.IGNORECASE,
)
SAFE_IDENTIFIER_PATTERN = re.compile(r'^[A-Za-z0-9_\-:@.]+$')


def is_truthy(value: Optional[str]) -> bool:
    """Return True for common truthy string values ('1', 'true', 'yes', etc.)."""
    if value is None:
        return False
    return str(value).strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def parse_limit(raw_value: Optional[str], default: int, max_value: int) -> int:
    """Parse an integer query param, clamped to [1, max_value]."""
    if raw_value is None:
        return default
    try:
        parsed = int(raw_value)
    except (TypeError, ValueError):
        return default
    return max(1, min(parsed, max_value))


def ensure_safe_input(
    value: Optional[str], field_name: str, *, allow_unicode: bool = False
) -> Optional[str]:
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


def normalize_plate(value: Optional[str]) -> str:
    """Normalize license plates by stripping separators and upper-casing."""
    if not value:
        return ''
    cleaned = re.sub(r'[^0-9A-Za-z\u0621-\u064A\u0660-\u0669]', '', value.upper())
    return cleaned


def extract_driver_token(request) -> Optional[str]:
    """Read Token/Bearer authorization header and return the token value."""
    auth_header = request.headers.get('Authorization') or request.META.get('HTTP_AUTHORIZATION')
    if not auth_header:
        return None
    auth_header = auth_header.strip()
    for prefix in ('Token ', 'Bearer '):
        if auth_header.startswith(prefix):
            return auth_header[len(prefix):].strip()
    return auth_header or None


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

def get_cache_version(namespace: str) -> int:
    version_key = f'api:{namespace}:version'
    version = cache.get(version_key)
    if version is None:
        cache.set(version_key, 1, None)
        return 1
    return int(version)


def bump_cache_version(namespace: str) -> None:
    version_key = f'api:{namespace}:version'
    if cache.get(version_key) is None:
        cache.set(version_key, 2, None)
        return
    try:
        cache.incr(version_key)
    except Exception:
        current = get_cache_version(namespace)
        cache.set(version_key, current + 1, None)


def build_cache_key(namespace: str, request) -> str:
    version = get_cache_version(namespace)
    signature = hashlib.md5(request.get_full_path().encode('utf-8')).hexdigest()
    return f'api:{namespace}:v{version}:{signature}'


def invalidate_bus_cache() -> None:
    bump_cache_version('buses')


def invalidate_driver_cache() -> None:
    bump_cache_version('drivers')


def invalidate_busstop_cache() -> None:
    bump_cache_version('bus-stops')


def invalidate_busline_cache() -> None:
    bump_cache_version('bus-lines')
    invalidate_busstop_cache()
    invalidate_bus_cache()
    invalidate_driver_cache()


# ---------------------------------------------------------------------------
# Geo / route helpers
# ---------------------------------------------------------------------------

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in kilometres between two lat/lon points."""
    R = 6371
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = (
        math.sin(dLat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dLon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def point_to_segment_distance(
    point_lat: float, point_lon: float,
    seg_start_lat: float, seg_start_lon: float,
    seg_end_lat: float, seg_end_lon: float,
) -> float:
    """Perpendicular distance (km) from a point to a line segment."""
    p_lat, p_lon = math.radians(point_lat), math.radians(point_lon)
    a_lat, a_lon = math.radians(seg_start_lat), math.radians(seg_start_lon)
    b_lat, b_lon = math.radians(seg_end_lat), math.radians(seg_end_lon)

    ab_lat = b_lat - a_lat
    ab_lon = b_lon - a_lon
    ap_lat = p_lat - a_lat
    ap_lon = p_lon - a_lon

    ab_sq = ab_lat * ab_lat + ab_lon * ab_lon
    if ab_sq == 0:
        return haversine(point_lat, point_lon, seg_start_lat, seg_start_lon)

    t = max(0, min(1, (ap_lat * ab_lat + ap_lon * ab_lon) / ab_sq))
    closest_lat = math.degrees(a_lat + t * ab_lat)
    closest_lon = math.degrees(a_lon + t * ab_lon)
    return haversine(point_lat, point_lon, closest_lat, closest_lon)


def snap_point_to_segment(
    point_lat: float, point_lon: float,
    seg_start_lat: float, seg_start_lon: float,
    seg_end_lat: float, seg_end_lon: float,
) -> Tuple[float, float, float]:
    """Project GPS point onto segment (A→B). Returns (snapped_lat, snapped_lon, distance_km)."""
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


def find_bus_position_on_route(
    lat: float, lon: float, stops: List
) -> Tuple[int, int, float]:
    """
    Determine which segment the bus is on (between which two stops).
    Returns (prev_stop_index, next_stop_index, min_distance_to_segment_km).
    """
    if not stops or len(stops) < 2:
        return (-1, -1, float('inf'))

    min_segment_distance = float('inf')
    best_prev_idx = 0
    best_next_idx = 1

    for i in range(len(stops) - 1):
        stop_a = stops[i]
        stop_b = stops[i + 1]

        if not (
            stop_a.bus_stop and stop_a.bus_stop.location
            and stop_b.bus_stop and stop_b.bus_stop.location
        ):
            continue

        dist = point_to_segment_distance(
            lat, lon,
            stop_a.bus_stop.location.latitude, stop_a.bus_stop.location.longitude,
            stop_b.bus_stop.location.latitude, stop_b.bus_stop.location.longitude,
        )

        if dist < min_segment_distance:
            min_segment_distance = dist
            best_prev_idx = i
            best_next_idx = i + 1

    return (best_prev_idx, best_next_idx, min_segment_distance)


def latest_speed_kmh(bus: Bus, default_speed_kmh: float = 30.0) -> float:
    """Return the latest reported speed (km/h) for a bus, falling back to default."""
    log = (
        BusLocationLog.objects.filter(bus=bus)
        .order_by('-timestamp')
        .first()
    )
    try:
        speed = float(log.speed) if log and log.speed is not None else default_speed_kmh
    except (TypeError, ValueError):
        speed = default_speed_kmh
    if speed < 3.0:
        return default_speed_kmh
    return speed


def ordered_stops_for_line(bus_line: BusLine) -> List[BusLineStop]:
    """Fetch and cache the ordered stops for a bus line."""
    if not bus_line:
        return []
    version = get_cache_version('bus-lines')
    cache_key = f"bus_line_stops:v{version}:{bus_line.route_id}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    stops = list(
        BusLineStop.objects.filter(bus_line=bus_line)
        .select_related('bus_stop__location')
        .order_by('order')
    )
    cache.set(cache_key, stops, 3600)
    return stops


def compute_cumulative_distances_from_point(
    lat: float, lon: float, stops: List[BusLineStop], arrival_threshold_km: float = 0.1
) -> Tuple[int, List[float]]:
    """
    Compute cumulative distances (km) from current position to each stop in circular route order.
    Returns (start_index, cumulative_distances).
    """
    if not stops:
        return 0, []

    distances_to_stops = [
        haversine(lat, lon, s.bus_stop.location.latitude, s.bus_stop.location.longitude)
        for s in stops
    ]
    nearest_idx = int(min(range(len(stops)), key=lambda i: distances_to_stops[i]))

    if distances_to_stops[nearest_idx] <= arrival_threshold_km and nearest_idx < len(stops) - 1:
        start_idx = (nearest_idx + 1) % len(stops)
    else:
        start_idx = nearest_idx

    cum_dists: List[float] = []
    first_stop_loc = stops[start_idx].bus_stop.location
    total = haversine(lat, lon, first_stop_loc.latitude, first_stop_loc.longitude)
    cum_dists.append(total)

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


def sum_distance_from_logs(logs) -> Tuple[float, int]:
    """Sum GPS point-to-point distances from a queryset of BusLocationLog."""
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
                prev_location.latitude, prev_location.longitude,
                location.latitude, location.longitude,
            )
        prev_location = location
    return total, points


import datetime as _datetime
from django.utils import timezone as _tz


def get_period_range(period: Optional[str]) -> Tuple[str, '_datetime.datetime', '_datetime.datetime']:
    now = _tz.now()
    key = (period or 'day').strip().lower()

    if key in {'week', 'weekly'}:
        start = now - _datetime.timedelta(days=now.weekday())
        key = 'week'
    elif key in {'month', 'monthly'}:
        start = now.replace(day=1)
        key = 'month'
    else:
        start = now
        key = 'day'

    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    return key, start, now
