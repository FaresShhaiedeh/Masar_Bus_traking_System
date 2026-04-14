# bus_tracking/admin.py

from django.contrib import admin
from django.db.models import Count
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

# Inline for BusLineStop to show stops within BusLine admin
class BusLineStopInline(admin.TabularInline):
    model = BusLineStop
    extra = 1
    fields = ('bus_stop', 'order', 'estimated_minutes_from_start', 'is_major_stop')
    ordering = ('order',)
    verbose_name = "موقف"
    verbose_name_plural = "المواقف في هذا الخط"


# Inline for DriverAccessKey to show access info within Driver admin
class DriverAccessKeyInline(admin.StackedInline):
    model = DriverAccessKey
    extra = 0
    max_num = 1
    can_delete = False
    verbose_name = "بيانات الوصول"
    verbose_name_plural = "بيانات الوصول"
    fields = (
        'access_code', 'expires_at', 'is_active', 'device_identifier',
        'last_login_at', 'rotated_at'
    )
    readonly_fields = ('last_login_at', 'device_identifier', 'rotated_at')
    
    def has_add_permission(self, request, obj=None):
        # Allow adding only if driver doesn't have access key yet
        if obj and hasattr(obj, 'access_key'):
            return False
        return True

@admin.register(BusLine)
class BusLineAdmin(admin.ModelAdmin):
    list_display = ('route_name', 'route_description', 'estimated_travel_time', 'get_stops_count')
    search_fields = ('route_name', 'route_description')
    inlines = [BusLineStopInline]
    show_full_result_count = False

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(line_stops_count=Count('line_stops', distinct=True))
    
    def get_stops_count(self, obj):
        return getattr(obj, 'line_stops_count', obj.line_stops.count())
    get_stops_count.short_description = 'عدد المواقف'

@admin.register(BusLineStop)
class BusLineStopAdmin(admin.ModelAdmin):
    list_display = ('bus_line', 'bus_stop', 'order', 'estimated_minutes_from_start', 'is_major_stop')
    list_filter = ('bus_line', 'is_major_stop')
    search_fields = ('bus_line__route_name', 'bus_stop__stop_name')
    ordering = ('bus_line', 'order')
    list_editable = ('order', 'estimated_minutes_from_start', 'is_major_stop')
    list_select_related = ('bus_line', 'bus_stop')

@admin.register(BusStop)
class BusStopAdmin(admin.ModelAdmin):
    list_display = ('stop_name', 'location', 'get_lines_count')
    search_fields = ('stop_name',)
    actions = ['delete_selected_stops']
    list_select_related = ('location',)
    show_full_result_count = False

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(stop_lines_count=Count('stop_lines', distinct=True))
    
    def get_lines_count(self, obj):
        return getattr(obj, 'stop_lines_count', obj.stop_lines.count())
    get_lines_count.short_description = 'عدد الخطوط'
    
    @admin.action(description='حذف المحطات المحددة')
    def delete_selected_stops(self, request, queryset):
        """حذف المحطات المحددة مع كل العلاقات"""
        count = 0
        for stop in queryset:
            try:
                # حذف جميع BusLineStop المرتبطة
                stop.stop_lines.all().delete()
                # حذف المحطة
                stop.delete()
                count += 1
            except Exception as e:
                self.message_user(request, f'خطأ في حذف {stop.stop_name}: {str(e)}', level='ERROR')
        
        self.message_user(request, f'تم حذف {count} محطة بنجاح', level='SUCCESS')
    
    def delete_model(self, request, obj):
        """حذف محطة واحدة"""
        try:
            # حذف جميع BusLineStop المرتبطة
            obj.stop_lines.all().delete()
            # حذف المحطة
            obj.delete()
            self.message_user(request, f'تم حذف {obj.stop_name} بنجاح', level='SUCCESS')
        except Exception as e:
            self.message_user(request, f'خطأ في حذف {obj.stop_name}: {str(e)}', level='ERROR')
            raise

@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('license_plate', 'bus_line', 'current_location', 'qr_code_value')
    list_filter = ('bus_line',)
    search_fields = ('license_plate', 'qr_code_value')
    list_select_related = ('bus_line', 'current_location')
    show_full_result_count = False

@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('driver_name', 'phone_number', 'license_number', 'assigned_bus', 'is_active', 'get_access_code', 'get_last_code_change')
    list_filter = ('is_active',)
    search_fields = ('driver_name', 'phone_number', 'license_number')
    list_editable = ('is_active',)
    inlines = [DriverAccessKeyInline]
    actions = ['regenerate_driver_codes']
    list_select_related = ('assigned_bus', 'access_key')
    show_full_result_count = False
    
    def get_access_code(self, obj):
        if hasattr(obj, 'access_key'):
            return obj.access_key.access_code
        return '—'
    get_access_code.short_description = 'الرمز الرباعي'
    
    def get_last_code_change(self, obj):
        if hasattr(obj, 'access_key') and obj.access_key.rotated_at:
            return obj.access_key.rotated_at.strftime('%Y-%m-%d %H:%M')
        return '—'
    get_last_code_change.short_description = 'آخر تغيير للرمز'

    @admin.action(description='🔄 إعادة توليد الرمز الرباعي للسائقين المحددين')
    def regenerate_driver_codes(self, request, queryset):
        """إعادة توليد الرموز الرباعية للسائقين المحددين"""
        from .models import DriverAccessKey
        
        success_count = 0
        errors = []
        
        for driver in queryset:
            if not hasattr(driver, 'access_key'):
                # إنشاء مفتاح جديد إذا لم يكن موجوداً
                try:
                    access_key = DriverAccessKey.issue_for_driver(driver)
                    success_count += 1
                    self.message_user(
                        request,
                        f'✅ {driver.driver_name}: تم إنشاء رمز جديد {access_key.access_code}',
                        level='SUCCESS'
                    )
                except Exception as e:
                    errors.append(f'{driver.driver_name}: {str(e)}')
            else:
                try:
                    old_code = driver.access_key.access_code
                    new_code = driver.access_key.regenerate_code()
                    success_count += 1
                    self.message_user(
                        request,
                        f'✅ {driver.driver_name}: تم تغيير الرمز من {old_code} إلى {new_code}',
                        level='SUCCESS'
                    )
                except ValueError as e:
                    errors.append(f'{driver.driver_name}: {str(e)}')
        
        if errors:
            for error in errors:
                self.message_user(request, f'❌ {error}', level='ERROR')


@admin.register(DriverAccessKey)
class DriverAccessKeyAdmin(admin.ModelAdmin):
    list_display = ('driver', 'access_code', 'expires_at', 'device_identifier', 'is_active', 'last_login_at', 'rotated_at')
    search_fields = ('driver__driver_name', 'access_code', 'device_identifier')
    list_filter = ('is_active',)
    actions = ['reset_device_binding', 'regenerate_access_codes']
    list_select_related = ('driver',)
    show_full_result_count = False

    @admin.action(description='إعادة تعيين الجهاز الموثوق')
    def reset_device_binding(self, request, queryset):
        updated = queryset.update(device_identifier=None)
        self.message_user(request, f'تمت إعادة تعيين الجهاز لـ {updated} من السائقين.')

    @admin.action(description='🔄 إعادة توليد الرمز الرباعي')
    def regenerate_access_codes(self, request, queryset):
        """إعادة توليد الرموز الرباعية للسائقين المحددين"""
        success_count = 0
        errors = []
        
        for access_key in queryset:
            try:
                old_code = access_key.access_code
                new_code = access_key.regenerate_code()
                success_count += 1
                self.message_user(
                    request, 
                    f'✅ {access_key.driver.driver_name}: تم تغيير الرمز من {old_code} إلى {new_code}',
                    level='SUCCESS'
                )
            except ValueError as e:
                errors.append(f'{access_key.driver.driver_name}: {str(e)}')
        
        if errors:
            for error in errors:
                self.message_user(request, f'❌ {error}', level='ERROR')

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('latitude', 'longitude')
    search_fields = ('latitude', 'longitude')

@admin.register(BusLocationLog)
class BusLocationLogAdmin(admin.ModelAdmin):
    list_display = ('bus', 'location', 'timestamp', 'speed')
    list_filter = ('bus', 'timestamp')
    search_fields = ('bus__license_plate',)
    date_hierarchy = 'timestamp'
    list_select_related = ('bus', 'location')
    show_full_result_count = False

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('alert_type', 'bus', 'timestamp', 'is_resolved')
    list_filter = ('alert_type', 'is_resolved', 'timestamp')
    search_fields = ('bus__license_plate', 'description')
    list_editable = ('is_resolved',)
    date_hierarchy = 'timestamp'
    list_select_related = ('bus',)
    show_full_result_count = False


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('complaint_id', 'complaint_type', 'status', 'bus_info', 'created_at')
    list_filter = ('complaint_type', 'status', 'created_at')
    search_fields = ('details', 'bus_info', 'contact_info')
    list_editable = ('status',)
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at')
    show_full_result_count = False
    fieldsets = (
        ('معلومات الشكوى', {
            'fields': ('complaint_type', 'details', 'bus_info', 'contact_info')
        }),
        ('الحالة', {
            'fields': ('status', 'admin_notes')
        }),
        ('التواريخ', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )