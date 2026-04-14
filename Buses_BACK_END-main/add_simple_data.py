"""
سكريبت بسيط لإضافة بيانات اختبار - متوافق مع النماذج الحقيقية
"""

import random
from bus_tracking.models import Bus, BusLine, BusStop, Location, Driver, DriverAccessKey, BusLineStop
from django.db import connection

print("=" * 60)
print("🚀 إضافة بيانات اختبار بسيطة...")
print("=" * 60)

# إحداثيات اللاذقية
LATAKIA_LAT = 35.520
LATAKIA_LON = 35.785

# أسماء خطوط
LINE_NAMES = [
    "الزراعة - المشروع الأخضر",
    "الزراعة - الرمل الجنوبي",
    "جامعة تشرين - الكورنيش",
    "القرداحة - اللاذقية",
    "كسب - اللاذقية",
]

# أسماء محطات
STOP_NAMES = [
    "محطة الزراعة", "جامعة تشرين", "الكورنيش", "الرمل الجنوبي", "المشروع الأخضر",
    "الصليبة", "الأوتوستراد", "برج إسلام", "الباروت", "الهنادي",
    "الصنوبر", "السكنتوري", "الأشرفية", "الطابيات", "المريقب"
]

print("\n🛣️  إنشاء الخطوط...")
lines = []
for i, name in enumerate(LINE_NAMES, 1):
    line, created = BusLine.objects.get_or_create(
        route_name=name,
        defaults={'route_description': f'خط {name}'}
    )
    lines.append(line)
    if created:
        print(f"   ✓ {name}")

print(f"✅ إجمالي الخطوط: {len(lines)}")

print("\n📍 إنشاء المحطات...")
stops = []
for name in STOP_NAMES:
    lat = LATAKIA_LAT + random.uniform(-0.03, 0.03)
    lon = LATAKIA_LON + random.uniform(-0.03, 0.03)
    
    location = Location.objects.create(latitude=lat, longitude=lon)
    stop, created = BusStop.objects.get_or_create(
        stop_name=name,
        defaults={'location': location}
    )
    stops.append(stop)
    if created:
        print(f"   ✓ {name}")

print(f"✅ إجمالي المحطات: {len(stops)}")

print("\n🔗 ربط المحطات بالخطوط...")
for line in lines:
    # اختر 5-8 محطات لكل خط
    line_stops = random.sample(stops, random.randint(5, 8))
    for order, stop in enumerate(line_stops, 1):
        BusLineStop.objects.get_or_create(
            bus_line=line,
            bus_stop=stop,
            order=order,
            defaults={'estimated_minutes_from_start': order * 5}
        )

print("✅ تم ربط المحطات بالخطوط")

print("\n🚌 إنشاء الباصات...")
buses = []
for i in range(1, 51):  # 50 باص
    license_plate = f"{'ل' if i % 2 else 'د'}{random.randint(10000, 99999)}"
    
    # تعيين خط عشوائي (90% من الباصات)
    assigned_line = random.choice(lines) if random.random() > 0.1 else None
    
    try:
        bus = Bus.objects.create(
            license_plate=license_plate,
            bus_line=assigned_line
        )
        buses.append(bus)
        if (i) % 10 == 0:
            print(f"   ✓ تم إنشاء {i} باص")
    except:
        pass

print(f"✅ إجمالي الباصات: {len(buses)}")

print("\n👨‍✈️ إنشاء السائقين...")
DRIVER_NAMES = ["محمد أحمد", "علي حسن", "خالد عمر", "يوسف خالد", "حسن علي"]
drivers = []

for i, bus in enumerate(buses[:5], 1):  # 5 سائقين فقط
    name = DRIVER_NAMES[i-1] if i <= len(DRIVER_NAMES) else f"سائق {i}"
    
    driver = Driver.objects.create(
        driver_name=name,
        phone_number=f"0999{random.randint(100000, 999999)}",
        license_number=f"LKA{random.randint(100000, 999999)}",
        assigned_bus=bus
    )
    drivers.append(driver)
    
    # إنشاء مفتاح دخول
    access_code = f"{random.randint(1000, 9999)}"
    DriverAccessKey.objects.create(
        driver=driver,
        access_code=access_code,
        is_active=True
    )
    print(f"   ✓ {name} (كود: {access_code})")

print(f"✅ إجمالي السائقين: {len(drivers)}")

print("\n" + "=" * 60)
print("📊 النتيجة النهائية:")
print("=" * 60)
print(f"🚌 الباصات: {Bus.objects.count()}")
print(f"   - نشطة: {Bus.objects.filter(bus_line__isnull=False).count()}")
print(f"🛣️  الخطوط: {BusLine.objects.count()}")
print(f"📍 المحطات: {BusStop.objects.count()}")
print(f"👨‍✈️ السائقون: {Driver.objects.count()}")
print("=" * 60)
print("✅ تم! جرب الآن:")
print("   http://localhost:8000/api/buses/")
print("=" * 60)
