# bus_tracking/views/reports.py
"""
Analytics and reporting endpoints.
"""

import datetime
import logging
from collections import defaultdict

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache

from ..models import Bus, BusLine, BusLineStop, BusLocationLog, BusStop, Alert, DriverAccessKey
from ._helpers import (
    is_truthy,
    parse_limit,
    get_period_range,
    sum_distance_from_logs,
    haversine,
    find_bus_position_on_route,
    ordered_stops_for_line,
)

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([AllowAny])
def fleet_performance(request):
    """
    Endpoint for n8n to fetch completed trips/logs for route compliance analysis.
    GET /api/analytics/fleet-performance/?hours=6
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
        .only('bus_line_id', 'order', 'bus_stop__location__latitude', 'bus_stop__location__longitude')
        .order_by('bus_line_id', 'order')
    ):
        stops_by_line_id[line_stop.bus_line_id].append(line_stop)

    data = []
    for bus in buses:
        logs = logs_by_bus_id.get(bus.bus_id, [])
        if not logs:
            continue

        ordered_stops = stops_by_line_id.get(bus.bus_line_id, [])
        planned_path = [
            {"lat": stop.bus_stop.location.latitude, "lon": stop.bus_stop.location.longitude}
            for stop in ordered_stops
            if stop.bus_stop and stop.bus_stop.location
        ]
        actual_path = [{"lat": log.location.latitude, "lon": log.location.longitude} for log in logs]

        data.append({
            "bus_id": bus.bus_id,
            "license_plate": bus.license_plate,
            "driver_name": driver_name_by_bus_id.get(bus.bus_id, "غير محدد"),
            "planned_path": planned_path,
            "actual_path": actual_path,
        })

    return Response(data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def bus_distance_report(request):
    """Distance report for all buses over a period (day/week/month)."""
    period, start_time, end_time = get_period_range(request.query_params.get('period'))
    total_buses = Bus.objects.count()
    limit = parse_limit(request.query_params.get('limit'), total_buses, max(total_buses, 1))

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

        distance_km, points_count = sum_distance_from_logs(logs)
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
    """
    Compute average headway (minutes between arrivals) at each stop per route.
    The proximity loop is bounded by line × stop count; logs are fetched per line to
    keep memory usage manageable.
    """
    period, start_time, end_time = get_period_range(request.query_params.get('period'))
    limit = parse_limit(request.query_params.get('limit'), 200, 2000)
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
                    location.latitude, location.longitude,
                    stop_location.latitude, stop_location.longitude,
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
            avg_minutes = None
            intervals = 0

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

    records.sort(key=lambda row: (row['avg_headway_minutes'] is None, -(row['avg_headway_minutes'] or 0)))

    return Response({
        'period': period,
        'start': start_time.isoformat(),
        'end': end_time.isoformat(),
        'threshold_km': threshold_km,
        'cooldown_minutes': cooldown_minutes,
        'records': records[:limit],
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def dashboard_metrics(request):
    """Fast aggregate metrics endpoint used by dashboard startup and refresh."""
    no_cache = is_truthy(request.query_params.get('no_cache'))
    cache_key = 'api:dashboard:metrics:v1'

    if not no_cache:
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached, status=status.HTTP_200_OK)

    now = timezone.now()
    active_threshold = now - datetime.timedelta(minutes=5)

    payload = {
        'total_buses': Bus.objects.count(),
        'active_buses': (
            BusLocationLog.objects.filter(timestamp__gte=active_threshold)
            .values('bus_id').distinct().count()
        ),
        'total_routes': BusLine.objects.count(),
        'total_stops': BusStop.objects.count(),
        'active_alerts': Alert.objects.filter(is_resolved=False).count(),
        'generated_at': now.isoformat(),
    }

    if not no_cache:
        cache.set(cache_key, payload, timeout=10)

    return Response(payload, status=status.HTTP_200_OK)
