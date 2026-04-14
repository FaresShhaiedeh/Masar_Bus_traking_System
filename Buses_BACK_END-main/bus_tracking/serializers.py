# bus_tracking/serializers.py

from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from .models import (
    Bus,
    BusLine,
    BusStop,
    Location,
    BusLocationLog,
    Alert,
    BusLineStop,
    Driver,
    Complaint
)

# This serializer must be defined BEFORE BusSerializer uses it.
class BusLineStopSerializer(serializers.ModelSerializer):
    """Serializer for individual stop in a line"""
    stop_id = serializers.CharField(source='bus_stop.stop_id', read_only=True)
    stop_name = serializers.CharField(source='bus_stop.stop_name', read_only=True)
    latitude = serializers.FloatField(source='bus_stop.location.latitude', read_only=True)
    longitude = serializers.FloatField(source='bus_stop.location.longitude', read_only=True)
    
    class Meta:
        model = BusLineStop
        fields = [
            'id', 
            'stop_id', 
            'stop_name', 
            'latitude', 
            'longitude', 
            'order', 
            'estimated_minutes_from_start', 
            'is_major_stop'
        ]

class BusLineSerializer(serializers.ModelSerializer):
    stops = BusLineStopSerializer(source='line_stops', many=True, read_only=True)
    stops_count = serializers.SerializerMethodField()

    def get_stops_count(self, obj):
        prefetched = getattr(obj, '_prefetched_objects_cache', {}).get('line_stops')
        if prefetched is not None:
            return len(prefetched)

        annotated_count = getattr(obj, 'stops_count', None)
        if annotated_count is not None:
            return int(annotated_count)

        return obj.line_stops.count()
    
    class Meta:
        model = BusLine
        fields = ['route_id', 'route_name', 'route_description', 'estimated_travel_time', 'stops', 'stops_count']

# Define LocationSerializer before BusSerializer uses it
class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['id', 'latitude', 'longitude']


class BusLineBriefSerializer(serializers.ModelSerializer):
    """Compact route representation for fast bus list endpoints."""

    class Meta:
        model = BusLine
        fields = ['route_id', 'route_name']


class ActiveBusSerializer(serializers.ModelSerializer):
    """Lightweight serializer used for high-volume active bus fetches."""

    bus_line = BusLineBriefSerializer(read_only=True)
    bus_line_id = serializers.IntegerField(source='bus_line.route_id', read_only=True)
    current_location = LocationSerializer(read_only=True)
    current_driver_name = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    last_update = serializers.DateTimeField(read_only=True)
    current_speed = serializers.SerializerMethodField()

    class Meta:
        model = Bus
        fields = [
            'bus_id',
            'license_plate',
            'qr_code_value',
            'bus_line',
            'bus_line_id',
            'current_location',
            'current_driver_name',
            'is_active',
            'last_update',
            'current_speed',
        ]

    def get_current_driver_name(self, obj):
        prefetched = getattr(obj, '_prefetched_objects_cache', {}).get('current_driver')
        if prefetched is not None:
            active_driver = next((driver for driver in prefetched if driver.is_active), None)
            return active_driver.driver_name if active_driver else None

        driver = obj.current_driver.filter(is_active=True).only('driver_name').first()
        return driver.driver_name if driver else None

    def get_is_active(self, obj):
        last_update = getattr(obj, 'last_update', None)
        if not last_update:
            return False
        return last_update >= timezone.now() - timedelta(seconds=60)

    def get_current_speed(self, obj):
        speed = getattr(obj, 'current_speed', None)
        return float(speed) if speed is not None else 0

class BusSerializer(serializers.ModelSerializer):
    # This field is for READING (GET requests). It shows the full nested object.
    # We name it something different to avoid a clash.
    bus_line = BusLineSerializer(read_only=True)
    
    # Include current location for real-time tracking
    current_location = LocationSerializer(read_only=True)
    
    # Include current driver information (read-only)
    # Since the relationship is reversed (Driver has assigned_bus), we need to get the driver differently
    current_driver_name = serializers.SerializerMethodField()
    
    def validate_qr_code_value(self, value):
        """Convert empty string to None to avoid unique constraint violation in SQL Server"""
        if value == '':
            return None
        return value
    
    # Dynamic fields based on real driver app activity
    is_active = serializers.SerializerMethodField()
    last_update = serializers.SerializerMethodField()
    current_speed = serializers.SerializerMethodField()

    def _get_latest_log_fields(self, obj):
        """
        Return latest timestamp/speed either from queryset annotations or cached DB lookup.
        """
        if hasattr(obj, 'last_update'):
            return getattr(obj, 'last_update', None), getattr(obj, 'current_speed', None)

        cache = self.context.setdefault('_latest_log_cache', {})
        if obj.pk in cache:
            return cache[obj.pk]

        last_log = (
            BusLocationLog.objects.filter(bus=obj)
            .only('timestamp', 'speed')
            .order_by('-timestamp')
            .first()
        )
        result = (
            last_log.timestamp if last_log else None,
            last_log.speed if last_log else None,
        )
        cache[obj.pk] = result
        return result
    
    def get_current_driver_name(self, obj):
        """Get the name of the driver assigned to this bus"""
        prefetched = getattr(obj, '_prefetched_objects_cache', {}).get('current_driver')
        if prefetched is not None:
            active_driver = next((driver for driver in prefetched if driver.is_active), None)
            return active_driver.driver_name if active_driver else None

        driver = obj.current_driver.filter(is_active=True).only('driver_name').first()
        return driver.driver_name if driver else None
    
    def get_is_active(self, obj):
        """
        الباص يعتبر نشط إذا أرسل تطبيق السائق موقع خلال آخر دقيقة
        Bus is active if driver app sent location in last 1 minute
        تطبيق السائق يرسل كل 30 ثانية، فدقيقة واحدة كافية للكشف الفوري عن التوقف
        """
        last_update, _ = self._get_latest_log_fields(obj)
        if not last_update:
            return False
        
        # دقيقة واحدة فقط - للكشف الفوري عند توقف تطبيق السائق
        time_threshold = timezone.now() - timedelta(seconds=60)
        is_active = last_update >= time_threshold
        
        return is_active
    
    def get_last_update(self, obj):
        """إرجاع وقت آخر تحديث موقع"""
        last_update, _ = self._get_latest_log_fields(obj)
        if last_update:
            return last_update.isoformat()
        return None
    
    def get_current_speed(self, obj):
        """إرجاع السرعة الحالية من آخر تحديث"""
        _, speed = self._get_latest_log_fields(obj)
        if speed is not None:
            return speed
        return 0
    
    # This field is for WRITING (POST/PUT requests). It accepts just the route's ID.
    # We use the actual model field name here. 'source' is not needed for writing.
    bus_line_id = serializers.PrimaryKeyRelatedField(
        queryset=BusLine.objects.all(),
        source='bus_line', # Links this to the 'bus_line' model field
        write_only=True,
        allow_null=True,   # Allows the bus to have no assigned route
        required=False     # Makes the field optional on submission
    )

    class Meta:
        model = Bus
        # The fields list now includes our new write_only field and current_location
        fields = ['bus_id', 'license_plate', 'qr_code_value', 'bus_line', 'bus_line_id', 
                  'current_location', 'current_driver_name', 'is_active', 'last_update', 'current_speed']


# --- Other Serializers (for completeness) ---

class BusStopSerializer(serializers.ModelSerializer):
    location = LocationSerializer(read_only=True)
    routes = serializers.SerializerMethodField()
    lines = serializers.SerializerMethodField()  # Kept for backward compatibility
    
    class Meta:
        model = BusStop
        fields = ['stop_id', 'stop_name', 'location', 'routes', 'lines']
    
    def get_routes(self, obj):
        """Get all bus routes/lines that pass through this stop"""
        prefetched = getattr(obj, '_prefetched_objects_cache', {}).get('stop_lines')
        if prefetched is not None:
            line_stops = sorted(prefetched, key=lambda ls: (ls.bus_line.route_name, ls.order))
        else:
            line_stops = BusLineStop.objects.filter(
                bus_stop=obj
            ).select_related('bus_line').order_by('bus_line__route_name', 'order')
        
        return [
            {
                'route_id': ls.bus_line.route_id,
                'route_name': ls.bus_line.route_name,
                'order': ls.order,
                'estimated_minutes': ls.estimated_minutes_from_start,
            } for ls in line_stops
        ]
    
    def get_lines(self, obj):
        """Get all bus lines that pass through this stop with order info (backward compatibility)"""
        return self.get_routes(obj)


class BusStopLiteSerializer(serializers.ModelSerializer):
    """Lightweight bus stop payload for map/list startup paths."""

    location = LocationSerializer(read_only=True)

    class Meta:
        model = BusStop
        fields = ['stop_id', 'stop_name', 'location']

class BusStopWithOrderSerializer(serializers.ModelSerializer):
    """Deprecated - use BusLineStopSerializer instead"""
    bus_stop = BusStopSerializer(read_only=True)
    
    class Meta:
        model = BusLineStop
        fields = ['id', 'bus_stop', 'order', 'estimated_minutes_from_start', 'is_major_stop']

class BusLocationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusLocationLog
        fields = '__all__'
        depth = 1

class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = '__all__'
        depth = 1


class AlertListSerializer(serializers.ModelSerializer):
    """Compact alert serializer for dashboard polling."""

    bus = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = ['alert_id', 'alert_type', 'message', 'timestamp', 'is_resolved', 'bus']

    def get_bus(self, obj):
        if not obj.bus_id:
            return None
        return {
            'bus_id': obj.bus.bus_id,
            'license_plate': obj.bus.license_plate,
        }


class DriverAssignedBusSerializer(serializers.ModelSerializer):
    """Compact bus snapshot for driver list endpoints."""

    bus_line = BusLineBriefSerializer(read_only=True)
    bus_line_id = serializers.IntegerField(source='bus_line.route_id', read_only=True)

    class Meta:
        model = Bus
        fields = ['bus_id', 'license_plate', 'bus_line', 'bus_line_id']

class DriverSerializer(serializers.ModelSerializer):
    # For reading - show full bus details
    assigned_bus_details = DriverAssignedBusSerializer(source='assigned_bus', read_only=True)
    
    # For writing - accept just the bus ID
    assigned_bus_id = serializers.PrimaryKeyRelatedField(
        queryset=Bus.objects.all(),
        source='assigned_bus',
        write_only=True,
        allow_null=True,
        required=False
    )
    
    # Dynamic is_active based on real-time data from driver app
    is_active = serializers.SerializerMethodField()
    last_activity = serializers.SerializerMethodField()
    
    # Access code from DriverAccessKey
    access_code = serializers.SerializerMethodField()
    
    class Meta:
        model = Driver
        fields = ['driver_id', 'driver_name', 'phone_number', 'license_number', 
              'assigned_bus', 'assigned_bus_details', 'assigned_bus_id', 'is_active', 'last_activity', 'access_code']
    
    def get_access_code(self, obj):
        """Get the access code from related DriverAccessKey"""
        if hasattr(obj, 'access_key') and obj.access_key:
            return obj.access_key.access_code
        return None

    def _get_last_activity_ts(self, obj):
        annotated_last_activity = getattr(obj, 'last_activity_ts', None)
        if annotated_last_activity is not None:
            return annotated_last_activity

        if not obj.assigned_bus_id:
            return None

        cache = self.context.setdefault('_driver_last_activity_cache', {})
        if obj.assigned_bus_id in cache:
            return cache[obj.assigned_bus_id]

        ts = (
            BusLocationLog.objects.filter(bus_id=obj.assigned_bus_id)
            .order_by('-timestamp')
            .values_list('timestamp', flat=True)
            .first()
        )
        cache[obj.assigned_bus_id] = ts
        return ts
    
    def get_is_active(self, obj):
        """
        السائق يعتبر نشط فقط إذا:
        1. لديه باص مخصص
        2. الباص أرسل تحديث موقع خلال آخر دقيقة
        """
        if not obj.assigned_bus:
            return False

        last_activity_ts = self._get_last_activity_ts(obj)
        if not last_activity_ts:
            return False
        
        # Active if last update was within 60 seconds (driver app sends every 30s)
        time_threshold = timezone.now() - timedelta(seconds=60)
        return last_activity_ts >= time_threshold
    
    def get_last_activity(self, obj):
        """
        إرجاع وقت آخر نشاط للسائق (آخر تحديث موقع من الباص)
        """
        if not obj.assigned_bus:
            return None

        last_activity_ts = self._get_last_activity_ts(obj)
        if last_activity_ts:
            return last_activity_ts.isoformat()
        return None


class ComplaintSerializer(serializers.ModelSerializer):
    """
    Serializer for user complaints
    سيريلايزر الشكاوي
    """
    complaint_type_display = serializers.CharField(source='get_complaint_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Complaint
        fields = [
            'complaint_id',
            'complaint_type',
            'complaint_type_display',
            'details',
            'bus_info',
            'contact_info',
            'status',
            'status_display',
            'admin_notes',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['complaint_id', 'status', 'admin_notes', 'created_at', 'updated_at']


class ComplaintCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating complaints (simpler, for user submission)
    """
    class Meta:
        model = Complaint
        fields = ['complaint_type', 'details', 'bus_info', 'contact_info']