# bus_tracking/views/integrations.py
"""
n8n and external integration endpoints.
"""

import logging
import math

from django.db import transaction
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from ..models import Bus, BusLine, DriverAccessKey
from ._helpers import invalidate_bus_cache, invalidate_driver_cache

logger = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([AllowAny])
def n8n_predictions_webhook(request):
    """
    n8n Webhook – receive AI bus-distribution predictions.
    POST /api/webhooks/n8n-predictions/
    """
    try:
        data = request.data
        predictions = data.get('recommendations', [])

        logger.info(f"[n8n] Received {len(predictions)} predictions at {data.get('timestamp', 'unknown')}")

        for pred in predictions:
            logger.info(
                f"[n8n] Route '{pred.get('route_name')}': "
                f"{pred.get('current_buses')} → {pred.get('recommended_buses')} buses "
                f"(priority: {pred.get('priority')}) | {pred.get('reason')}"
            )

        return Response({
            'status': 'success',
            'message': 'تم استقبال التنبؤات بنجاح',
            'received_predictions': len(predictions),
            'timestamp': data.get('timestamp'),
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"[n8n] Error processing predictions: {e}", exc_info=True)
        return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def send_driver_notification(request):
    """
    Send a notification to a specific driver via WebSocket.
    POST /api/driver-notifications/send/
    """
    try:
        driver_id = request.data.get('driver_id')
        message = request.data.get('message')
        route_id = request.data.get('route_id')

        if not driver_id or not message:
            return Response(
                {'status': 'error', 'message': 'driver_id و message مطلوبان'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        logger.info(f"[Notification] Driver {driver_id}: {message}")

        # TODO: send via WebSocket group 'driver_{driver_id}' when driver WS channel is implemented
        return Response({
            'status': 'success',
            'message': 'تم إرسال الإشعار بنجاح',
            'driver_id': driver_id,
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"[Notification] Error: {e}", exc_info=True)
        return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def emergency_dispatch(request):
    """
    Dispatch an available bus to a crowded route.
    POST /api/emergency-dispatch/
    """
    try:
        route_id = request.data.get('route_id')
        reason = request.data.get('reason', 'ازدحام غير متوقع')

        if not route_id:
            return Response({'status': 'error', 'message': 'route_id مطلوب'}, status=status.HTTP_400_BAD_REQUEST)

        logger.info(f"[Emergency] Dispatch request for route {route_id}: {reason}")

        available_buses = Bus.objects.filter(driver__isnull=False, bus_line__isnull=True)[:1]

        if available_buses.exists():
            bus = available_buses.first()
            try:
                bus.bus_line_id = int(route_id)
                bus.save()
                invalidate_bus_cache()
                logger.info(f"[Emergency] Bus {bus.license_plate} dispatched to route {route_id}")
                return Response({
                    'status': 'bus_dispatched',
                    'message': 'تم نشر باص طوارئ بنجاح',
                    'bus_id': bus.bus_id,
                    'bus_number': bus.license_plate,
                    'route_id': route_id,
                }, status=status.HTTP_200_OK)
            except (ValueError, BusLine.DoesNotExist):
                return Response({'status': 'error', 'message': 'رقم الخط غير صحيح'}, status=status.HTTP_400_BAD_REQUEST)
        else:
            logger.warning("[Emergency] No available buses for dispatch")
            return Response({'status': 'no_available_buses', 'message': 'لا توجد باصات متاحة حالياً'}, status=status.HTTP_404_NOT_FOUND)

    except Exception as e:
        logger.error(f"[Emergency] Error: {e}", exc_info=True)
        return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def apply_daily_allocations(request):
    """
    Apply daily bus allocations from n8n by assigning buses to routes.
    Body: { allocations: [{route_id, allocated_buses, rationale?}] }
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
            return Response({'status': 'error', 'message': 'كل عنصر يجب أن يكون كائن.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            route_id = int(item.get('route_id'))
            allocated = int(item.get('allocated_buses'))
        except (TypeError, ValueError):
            return Response({'status': 'error', 'message': 'route_id و allocated_buses يجب أن يكونا أرقامًا صحيحة.'}, status=status.HTTP_400_BAD_REQUEST)
        if allocated < 0:
            return Response({'status': 'error', 'message': 'allocated_buses لا يمكن أن يكون سالبًا.'}, status=status.HTTP_400_BAD_REQUEST)
        targets[route_id] = allocated

    route_ids = list(targets.keys())
    existing_routes = set(BusLine.objects.filter(route_id__in=route_ids).values_list('route_id', flat=True))
    missing_routes = sorted(set(route_ids) - existing_routes)
    for rid in missing_routes:
        targets.pop(rid, None)
    route_ids = list(targets.keys())

    if not route_ids:
        return Response({'status': 'error', 'message': 'route_id غير موجودة.', 'missing_routes': missing_routes}, status=status.HTTP_400_BAD_REQUEST)

    buses = list(Bus.objects.select_related('bus_line').order_by('bus_id'))
    total_buses = len(buses)
    if total_buses == 0:
        return Response({'status': 'error', 'message': 'لا توجد باصات متاحة للتوزيع.'}, status=status.HTTP_400_BAD_REQUEST)

    # Ensure minimum 90% bus utilisation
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

    for route_id in route_ids:
        desired = targets[route_id]
        assigned = current_by_route.get(route_id, [])
        keep = assigned[:desired]
        surplus = assigned[desired:]
        for bus in keep:
            desired_assignments[bus.bus_id] = route_id
        pool.extend(surplus)
        summary[route_id] = {'requested': desired, 'kept': len(keep), 'assigned_from_pool': 0}

    for route_id in route_ids:
        desired = targets[route_id]
        current_count = sum(1 for v in desired_assignments.values() if v == route_id)
        shortage = desired - current_count
        if shortage <= 0:
            continue
        if len(pool) < shortage:
            return Response({
                'status': 'error',
                'message': 'عدد الباصات المتاحة أقل من المطلوب للتوزيع.',
                'available_buses': total_buses,
                'required_buses': sum(targets.values()),
            }, status=status.HTTP_400_BAD_REQUEST)
        selected = pool[:shortage]
        pool = pool[shortage:]
        for bus in selected:
            desired_assignments[bus.bus_id] = route_id
        summary[route_id]['assigned_from_pool'] = len(selected)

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

    invalidate_bus_cache()
    invalidate_driver_cache()

    logger.info(f"[Allocations] Updated {len(to_update)} bus assignments")

    return Response({
        'status': 'success',
        'updated_buses': len(to_update),
        'total_buses': total_buses,
        'unassigned_buses': sum(1 for v in desired_assignments.values() if v is None),
        'allocations_summary': summary,
        'ignored_routes': missing_routes,
    }, status=status.HTTP_200_OK)
