# bus_tracking/views/drivers.py
"""
Driver-related views: DriverViewSet and DriverAuthView.
"""

import logging

from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from django.db.models import Subquery, OuterRef

from ..models import Bus, BusLine, BusLocationLog, Driver, DriverAccessKey
from ..serializers import DriverSerializer
from ._helpers import (
    ensure_safe_input,
    normalize_plate,
    extract_driver_token,
    invalidate_driver_cache,
    invalidate_bus_cache,
    build_cache_key,
    is_truthy,
    get_cache_version,
)
from django.core.cache import cache

logger = logging.getLogger(__name__)


class DriverAuthView(APIView):
    """
    Authenticate drivers using access codes and bind them to a single device.
    POST /api/driver-auth/login/
    """
    permission_classes = [AllowAny]

    def post(self, request):
        driver_code = request.data.get('driver_code')
        bus_id_raw = request.data.get('bus_id')
        bus_number_raw = request.data.get('bus_number') or request.data.get('license_plate')
        device_id = request.data.get('device_id')

        try:
            driver_code = ensure_safe_input(driver_code, 'driver_code')
            device_id = ensure_safe_input(device_id, 'device_id')
            bus_id_raw = ensure_safe_input(bus_id_raw, 'bus_id') if bus_id_raw not in (None, '') else None
            if bus_number_raw:
                bus_number_raw = ensure_safe_input(bus_number_raw, 'bus_number', allow_unicode=True)
        except ValidationError as exc:
            return Response(
                {'detail': 'المدخلات تحتوي على أحرف غير مسموحة.', 'errors': exc.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bus_number = (bus_number_raw or '').strip() or None
        bus_id_value = str(bus_id_raw).strip() if bus_id_raw not in (None, '') else None

        if not driver_code or not device_id or (not bus_id_value and not bus_number):
            return Response(
                {'detail': 'الرجاء إدخال رمز السائق، نمرة الحافلة (أو رقمها الداخلي)، ومعرف الجهاز.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bus_id_int = None
        if bus_id_value:
            try:
                bus_id_int = int(bus_id_value)
            except (TypeError, ValueError):
                return Response({'detail': 'رقم الحافلة غير صالح.'}, status=status.HTTP_400_BAD_REQUEST)

        normalized_plate = normalize_plate(bus_number)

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
            stored_plate = normalize_plate(bus.license_plate)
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
        logger.info(f"Driver '{driver.driver_name}' logged in on device '{device_id}'")

        return Response({
            'driver_token': token,
            'driver_id': driver.driver_id,
            'driver_name': driver.driver_name,
            'bus': {
                'bus_id': bus.bus_id,
                'license_plate': bus.license_plate,
                'line_id': line.route_id if line else None,
                'line_name': line.route_name if line else None,
            },
        }, status=status.HTTP_200_OK)


class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.select_related('access_key', 'assigned_bus').all()
    serializer_class = DriverSerializer

    def get_permissions(self):
        """Public read and write for testing."""
        return [AllowAny()]

    def get_queryset(self):
        latest_activity = BusLocationLog.objects.filter(
            bus_id=OuterRef('assigned_bus_id')
        ).order_by('-timestamp')

        return (
            Driver.objects.select_related('access_key', 'assigned_bus__bus_line')
            .annotate(last_activity_ts=Subquery(latest_activity.values('timestamp')[:1]))
        )

    def list(self, request, *args, **kwargs):
        if is_truthy(request.query_params.get('no_cache')):
            return super().list(request, *args, **kwargs)

        cache_key = build_cache_key('drivers', request)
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
        invalidate_driver_cache()
        invalidate_bus_cache()
        logger.info(f"New driver created: '{driver.driver_name}' (id={driver.driver_id})")
        return Response(self.get_serializer(driver).data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        driver = serializer.save()
        invalidate_driver_cache()
        invalidate_bus_cache()
        return Response(self.get_serializer(driver).data)

    def destroy(self, request, *args, **kwargs):
        response = super().destroy(request, *args, **kwargs)
        invalidate_driver_cache()
        invalidate_bus_cache()
        return response

    @action(detail=True, methods=['post'], url_path='issue-access-code')
    def issue_access_code(self, request, pk=None):
        driver = self.get_object()
        access_key = DriverAccessKey.issue_for_driver(driver)
        invalidate_driver_cache()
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
        """
        driver = self.get_object()

        if not hasattr(driver, 'access_key'):
            access_key = DriverAccessKey.issue_for_driver(driver)
            return Response({
                'success': True,
                'driver_id': driver.driver_id,
                'driver_name': driver.driver_name,
                'new_access_code': access_key.access_code,
                'old_code_invalidated': False,
                'device_reset': False,
                'regenerated_at': access_key.created_at.isoformat(),
                'message': 'تم إنشاء رمز جديد للسائق',
            }, status=status.HTTP_200_OK)

        access_key = driver.access_key
        old_code = access_key.access_code

        try:
            new_code = access_key.regenerate_code()
        except ValueError as e:
            return Response({'success': False, 'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        invalidate_driver_cache()
        logger.info(f"Access code regenerated for driver '{driver.driver_name}' (id={driver.driver_id})")

        return Response({
            'success': True,
            'driver_id': driver.driver_id,
            'driver_name': driver.driver_name,
            'new_access_code': new_code,
            'old_code_invalidated': True,
            'device_reset': True,
            'regenerated_at': access_key.rotated_at.isoformat(),
            'message': f'تم تغيير الرمز بنجاح. الرمز القديم ({old_code}) لم يعد صالحاً.',
        }, status=status.HTTP_200_OK)
