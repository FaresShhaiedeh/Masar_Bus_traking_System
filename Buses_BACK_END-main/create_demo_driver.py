"""
إنشاء سائق و token للباص 123 (للديمو)
"""
import os
import django
import secrets

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'BusTrackingSystem.settings')
django.setup()

from bus_tracking.models import Driver, Bus, DriverAccessKey

def create_demo_driver():
    """Create driver with valid API token for bus 123"""
    print("="*60)
    print("🚗 إنشاء سائق للباص 123 (Demo)")
    print("="*60)
    
    # Get bus 123
    try:
        bus = Bus.objects.get(license_plate="123")
        print(f"✅ وجدنا الباص: {bus.license_plate} (ID: {bus.bus_id})")
    except Bus.DoesNotExist:
        print("❌ الباص 123 غير موجود")
        return
    
    # Check if driver exists
    driver = Driver.objects.filter(assigned_bus=bus).first()
    
    if not driver:
        # Create new driver
        driver = Driver.objects.create(
            driver_name="سائق ديمو",
            phone_number="0933000000",
            license_number="DEMO-123",
            assigned_bus=bus,
            is_active=True
        )
        print(f"✅ تم إنشاء سائق جديد: {driver.driver_name}")
    else:
        print(f"✅ السائق موجود: {driver.driver_name}")
    
    # Create or update DriverAccessKey with API token
    try:
        access_key = driver.access_key
        if not access_key.api_token:
            access_key.api_token = secrets.token_urlsafe(32)
            access_key.save()
            print(f"✅ تم تحديث API Token")
        print(f"   API Token: {access_key.api_token}")
    except DriverAccessKey.DoesNotExist:
        # Create new access key
        access_key = DriverAccessKey.objects.create(
            driver=driver,
            access_code="1234",  # Simple PIN for demo
            api_token=secrets.token_urlsafe(32),
            device_identifier="DEMO-DEVICE-123",
            is_active=True
        )
        print(f"✅ تم إنشاء Access Key جديد")
        print(f"   Access Code: {access_key.access_code}")
        print(f"   API Token: {access_key.api_token}")
    
    print("\n" + "="*60)
    print("📋 معلومات للديمو:")
    print(f"   Bus ID: {bus.bus_id}")
    print(f"   Driver: {driver.driver_name}")
    print(f"   API Token: {access_key.api_token}")
    print(f"   Device ID: DEMO-DEVICE-123")
    print("="*60)
    
    return access_key.api_token

if __name__ == '__main__':
    create_demo_driver()
