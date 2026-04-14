"""
ربط السائق test_2 بالحافلة 1234
"""
import os
import django
import secrets

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BusTrackingSystem.settings')
django.setup()

from bus_tracking.models import Driver, Bus, DriverAccessKey

# Get bus 1234
try:
    bus = Bus.objects.get(license_plate="1234")
    print(f"✅ وجدنا الحافلة: {bus.license_plate} (ID: {bus.bus_id})")
except Bus.DoesNotExist:
    print("❌ الحافلة 1234 غير موجودة")
    exit()

# Get driver test_2
try:
    driver = Driver.objects.get(driver_name="TEST_2")
    print(f"✅ وجدنا السائق: {driver.driver_name}")
except Driver.DoesNotExist:
    print("❌ السائق TEST_2 غير موجود")
    exit()

# Update driver assignment
driver.assigned_bus = bus
driver.save()
print(f"✅ تم ربط السائق {driver.driver_name} بالحافلة {bus.license_plate}")

# Update or create DriverAccessKey
try:
    access_key = driver.access_key
    if not access_key.api_token:
        access_key.api_token = secrets.token_urlsafe(32)
    access_key.device_identifier = 'DEMO-DEVICE-1234'
    access_key.is_active = True
    access_key.save()
    print(f"✅ تم تحديث Access Key")
except DriverAccessKey.DoesNotExist:
    access_key = DriverAccessKey.objects.create(
        driver=driver,
        access_code="5678",
        api_token=secrets.token_urlsafe(32),
        device_identifier="DEMO-DEVICE-1234",
        is_active=True
    )
    print(f"✅ تم إنشاء Access Key جديد")

print("\n" + "="*60)
print("📋 معلومات الديمو:")
print(f"   الحافلة: {bus.license_plate} (ID: {bus.bus_id})")
print(f"   السائق: {driver.driver_name}")
print(f"   API Token: {access_key.api_token}")
print(f"   Device ID: DEMO-DEVICE-1234")
print("="*60)
