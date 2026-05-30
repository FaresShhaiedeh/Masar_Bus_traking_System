# bus_tracking/views/stops.py
"""
Bus stop views: BusStopViewSet and bus_line_stop_detail_view.
"""

import logging

from django.db import transaction, connection
from django.db.models import Prefetch, Max
from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from ..models import BusLineStop, BusStop, BusLine, Location
from ..serializers import BusStopSerializer, BusStopLiteSerializer
from ._helpers import (
    is_truthy,
    parse_limit,
    build_cache_key,
    invalidate_busline_cache,
)
from django.core.cache import cache

logger = logging.getLogger(__name__)


class BusStopViewSet(viewsets.ModelViewSet):
    queryset = BusStop.objects.all()
    serializer_class = BusStopSerializer

    def get_permissions(self):
        """Public read and write for testing."""
        return [AllowAny()]

    def get_serializer_class(self):
        lite_mode = (
            is_truthy(self.request.query_params.get('lite'))
            or is_truthy(self.request.query_params.get('map'))
        )
        if self.action == 'list' and lite_mode:
            return BusStopLiteSerializer
        return BusStopSerializer

    def get_queryset(self):
        lite_mode = (
            is_truthy(self.request.query_params.get('lite'))
            or is_truthy(self.request.query_params.get('map'))
        )
        base_queryset = BusStop.objects.select_related('location')

        if lite_mode:
            return base_queryset

        return base_queryset.prefetch_related(
            Prefetch(
                'stop_lines',
                queryset=BusLineStop.objects.select_related('bus_line').order_by('bus_line__route_name', 'order'),
            )
        )

    def list(self, request, *args, **kwargs):
        if is_truthy(request.query_params.get('no_cache')):
            queryset = self.filter_queryset(self.get_queryset())
            limit = parse_limit(request.query_params.get('limit'), 400, 2000)
            serializer = self.get_serializer(queryset[:limit], many=True)
            return Response(serializer.data)

        cache_key = build_cache_key('bus-stops', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        queryset = self.filter_queryset(self.get_queryset())
        limit = parse_limit(request.query_params.get('limit'), 400, 2000)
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
            return Response(
                {'error': 'stop_name, latitude, and longitude are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        location = Location.objects.create(latitude=latitude, longitude=longitude)
        bus_stop = BusStop.objects.create(stop_name=stop_name, location=location)

        if route_id:
            try:
                bus_line = BusLine.objects.get(route_id=route_id)
                last_order = (
                    BusLineStop.objects.filter(bus_line=bus_line)
                    .aggregate(max_order=Max('order'))['max_order'] or 0
                )
                BusLineStop.objects.create(
                    bus_line=bus_line,
                    bus_stop=bus_stop,
                    order=last_order + 1,
                    estimated_minutes_from_start=(last_order + 1) * 5,
                )
            except BusLine.DoesNotExist:
                pass

        serializer = self.get_serializer(bus_stop)
        invalidate_busline_cache()
        logger.info(f"Bus stop created: '{stop_name}' (id={bus_stop.stop_id})")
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

        if route_id:
            try:
                BusLineStop.objects.filter(bus_stop=instance).delete()
                bus_line = BusLine.objects.get(route_id=route_id)
                last_order = (
                    BusLineStop.objects.filter(bus_line=bus_line)
                    .aggregate(max_order=Max('order'))['max_order'] or 0
                )
                BusLineStop.objects.create(
                    bus_line=bus_line,
                    bus_stop=instance,
                    order=last_order + 1,
                    estimated_minutes_from_start=(last_order + 1) * 5,
                )
            except BusLine.DoesNotExist:
                pass
        elif route_id == '':
            BusLineStop.objects.filter(bus_stop=instance).delete()

        instance.save()
        serializer = self.get_serializer(instance)
        invalidate_busline_cache()
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        """حذف محطة مع علاقاتها."""
        try:
            instance = self.get_object()
            stop_id = instance.stop_id
            logger.info(f"Deleting bus stop: {stop_id} - {instance.stop_name}")

            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM bus_tracking_routesegment WHERE from_stop_id = %s OR to_stop_id = %s",
                        [stop_id, stop_id],
                    )
                BusLineStop.objects.filter(bus_stop_id=stop_id).delete()
                BusStop.objects.filter(stop_id=stop_id).delete()

            invalidate_busline_cache()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.error(f"Error deleting bus stop {kwargs.get('pk')}: {e}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
def bus_line_stop_detail_view(request, pk):
    """Delete a specific BusLineStop relationship entry."""
    try:
        bus_line_stop = BusLineStop.objects.get(pk=pk)
    except BusLineStop.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    bus_line_stop.delete()
    invalidate_busline_cache()
    return Response(status=status.HTTP_204_NO_CONTENT)
