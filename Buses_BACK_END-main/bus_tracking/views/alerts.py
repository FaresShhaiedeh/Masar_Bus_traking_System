# bus_tracking/views/alerts.py
"""
Alert views: AlertViewSet.
"""

import logging

from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.core.cache import cache

from ..models import Alert
from ..serializers import AlertSerializer, AlertListSerializer
from ._helpers import is_truthy, parse_limit, build_cache_key

logger = logging.getLogger(__name__)


class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer

    def get_permissions(self):
        """Public read and write for testing."""
        return [AllowAny()]

    def get_queryset(self):
        queryset = Alert.objects.select_related('bus').order_by('-timestamp')
        if is_truthy(self.request.query_params.get('active_only')):
            queryset = queryset.filter(is_resolved=False)
        return queryset

    def get_serializer_class(self):
        compact = is_truthy(self.request.query_params.get('compact')) or is_truthy(
            self.request.query_params.get('active_only')
        )
        if self.action == 'list' and compact:
            return AlertListSerializer
        return AlertSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        limit = parse_limit(request.query_params.get('limit'), 100, 500)

        if is_truthy(request.query_params.get('no_cache')):
            serializer = self.get_serializer(queryset[:limit], many=True)
            return Response(serializer.data)

        cache_key = build_cache_key('alerts', request)
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)

        serializer = self.get_serializer(queryset[:limit], many=True)
        response_data = serializer.data
        cache.set(cache_key, response_data, timeout=5)
        return Response(response_data)
