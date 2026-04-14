"""
سكريبت لإنشاء بيانات اختبار واقعية لنظام الباصات في اللاذقية
300 باص نشط + 300 محطة + 30 خط

الاستخدام:
python manage.py shell < generate_test_data.py
"""

import random
from bus_tracking.models import Bus, BusLine, BusStop, Location, Driver, DriverAccessKey, BusLineStop

print("=" * 60)
print("🚀 بدء إنشاء البيانات الوهمية لمدينة اللاذقية...")
print("=" * 60)

# إحداثيات مدينة اللاذقية (حدود المدينة)
LATAKIA_BOUNDS = {
    'min_lat': 35.490,
    'max_lat': 35.550,
    'min_lon': 35.760,
    'max_lon': 35.810
}

# أسماء خطوط واقعية في اللاذقية
BUS_LINES_DATA = [
    {"name": "الزراعة - المشروع الأخضر", "color": "#FF6B6B"},
    {"name": "الزراعة - الرمل الجنوبي", "color": "#4ECDC4"},
    {"name": "الزراعة - الصليبة", "color": "#45B7D1"},
    {"name": "الزراعة - الأوتوستراد", "color": "#96CEB4"},
    {"name": "الزراعة - برج إسلام", "color": "#FFEAA7"},
    {"name": "جامعة تشرين - الكورنيش", "color": "#DFE6E9"},
    {"name": "جامعة تشرين - الزراعة", "color": "#74B9FF"},
    {"name": "القرداحة - اللاذقية", "color": "#A29BFE"},
    {"name": "كسب - اللاذقية", "color": "#FD79A8"},
    {"name": "صلنفة - اللاذقية", "color": "#FDCB6E"},
    {"name": "الحفة - اللاذقية", "color": "#6C5CE7"},
    {"name": "جبلة - اللاذقية", "color": "#00B894"},
    {"name": "بانياس - اللاذقية", "color": "#E17055"},
    {"name": "الباروت - الزراعة", "color": "#0984E3"},
    {"name": "الهنادي - الزراعة", "color": "#00CEC9"},
    {"name": "الرمل الشمالي - الزراعة", "color": "#FDCB6E"},
    {"name": "الصنوبر - الزراعة", "color": "#D63031"},
    {"name": "السكنتوري - الزراعة", "color": "#55EFC4"},
    {"name": "الأشرفية - الزراعة", "color": "#FAB1A0"},
    {"name": "الطابيات - الزراعة", "color": "#A29BFE"},
    {"name": "المريقب - الزراعة", "color": "#74B9FF"},
    {"name": "الشاطئ الأزرق - الزراعة", "color": "#81ECEC"},
    {"name": "الكورنيش الجنوبي - الكورنيش الشمالي", "color": "#FF7675"},
    {"name": "الملعب البلدي - الزراعة", "color": "#FD79A8"},
    {"name": "المدينة الرياضية - الزراعة", "color": "#FDCB6E"},
    {"name": "المشفى الوطني - الزراعة", "color": "#6C5CE7"},
    {"name": "مشفى الأطفال - الزراعة", "color": "#00B894"},
    {"name": "8 آذار - الزراعة", "color": "#E17055"},
    {"name": "الكليات - الزراعة", "color": "#0984E3"},
    {"name": "داخلي شامل (جولة كاملة)", "color": "#2D3436"}
]

# أسماء محطات واقعية
STOP_NAMES = [
    # محطات رئيسية
    "محطة الزراعة", "جامعة تشرين", "الكورنيش", "الرمل الجنوبي", "الرمل الشمالي",
    "المشروع الأخضر", "الصليبة", "الأوتوستراد", "برج إسلام", "الباروت",
    "الهنادي", "الصنوبر", "السكنتوري", "الأشرفية", "الطابيات",
    "المريقب", "الشاطئ الأزرق", "الكورنيش الجنوبي", "الكورنيش الشمالي",
    "الملعب البلدي", "المدينة الرياضية", "المشفى الوطني", "مشفى الأطفال",
    "8 آذار", "الكليات", "ساحة 14 رمضان", "ساحة الشهداء", "ساحة الزيرة",
    
    # محطات فرعية
    "دوار الزراعة", "دوار الكورنيش", "دوار الرمل", "دوار الصليبة",
    "إشارة الأوتوستراد", "إشارة برج إسلام", "إشارة الباروت", "إشارة الهنادي",
    "جامع الزراعة", "جامع الكورنيش", "جامع الرمل", "جامع الصليبة",
    "مدرسة الأمل", "مدرسة الشهيد", "مدرسة النور", "مدرسة الحرية",
    "مركز البريد", "مركز الاتصالات", "مركز الضرائب", "مركز الأحوال",
    "سوق الزراعة", "سوق الهال", "سوق الحلويات", "سوق الخضار",
    "مطعم النجمة", "مطعم البحر", "مطعم الجبل", "مطعم الشام",
    "فندق المتوسط", "فندق الكوثر", "فندق السفير", "فندق الياسمين",
    "بنك سورية", "بنك الشام", "بنك البركة", "بنك قطر الوطني",
    "صيدلية الحياة", "صيدلية الشفاء", "صيدلية الأمل", "صيدلية النور",
    "مخبز الزراعة", "مخبز الكورنيش", "مخبز الرمل", "مخبز الصليبة",
    "محطة محروقات", "محطة غسيل", "محطة صيانة", "محطة فحص",
    "مول سيتي سنتر", "مول تشرين", "مول اللاذقية", "مول الشام",
    "حديقة الزراعة", "حديقة الأطفال", "حديقة الشعب", "حديقة المدينة",
]

# توليد 300 محطة إضافية
for i in range(300 - len(STOP_NAMES)):
    area = random.choice(["الزراعة", "الكورنيش", "الرمل", "الصليبة", "الباروت", "الهنادي", "الصنوبر"])
    STOP_NAMES.append(f"{area} - محطة {i+1}")

def random_lat_lon():
    """توليد إحداثيات عشوائية ضمن حدود اللاذقية"""
    lat = random.uniform(LATAKIA_BOUNDS['min_lat'], LATAKIA_BOUNDS['max_lat'])
    lon = random.uniform(LATAKIA_BOUNDS['min_lon'], LATAKIA_BOUNDS['max_lon'])
    return round(lat, 6), round(lon, 6)

# حذف البيانات القديمة (اختياري)
print("\n🗑️  حذف البيانات القديمة...")
BusLineStop.objects.all().delete()
DriverAccessKey.objects.all().delete()
Driver.objects.all().delete()
Bus.objects.all().delete()
BusLine.objects.all().delete()
BusStop.objects.all().delete()
Location.objects.all().delete()

print("✅ تم حذف البيانات القديمة\n")

# ===== 1. إنشاء 300 موقف (محطة) =====
print("📍 إنشاء 300 محطة...")
stops = []
for i in range(300):
    lat, lon = random_lat_lon()
    location = Location.objects.create(latitude=lat, longitude=lon)
    stop = BusStop.objects.create(
        stop_name=STOP_NAMES[i % len(STOP_NAMES)] if i < len(STOP_NAMES) else f"محطة {i+1}",
        location=location
    )
    stops.append(stop)
    if (i + 1) % 50 == 0:
        print(f"   ✓ تم إنشاء {i+1} محطة")

print(f"✅ تم إنشاء {len(stops)} محطة\n")

# ===== 2. إنشاء 30 خط =====
print("🛣️  إنشاء 30 خط...")
lines = []
for i in range(30):
    line_data = BUS_LINES_DATA[i]
    line = BusLine.objects.create(
        route_name=line_data["name"],
        route_description=f"خط {line_data['name']} - خدمة نقل داخلي في اللاذقية",
        route_color=line_data["color"]
    )
    lines.append(line)
    
    # ربط 8-15 محطة لكل خط
    num_stops = random.randint(8, 15)
    selected_stops = random.sample(stops, num_stops)
    
    for order, stop in enumerate(selected_stops, start=1):
        BusLineStop.objects.create(
            bus_line=line,
            bus_stop=stop,
            order=order,
            estimated_minutes_from_start=order * random.randint(3, 7)
        )
    
    print(f"   ✓ خط {i+1}: {line_data['name']} ({num_stops} محطة)")

print(f"✅ تم إنشاء {len(lines)} خط\n")

# ===== 3. إنشاء 300 سائق =====
print("👨‍✈️ إنشاء 300 سائق...")
drivers = []
driver_names = [
    "محمد", "أحمد", "علي", "حسن", "حسين", "خالد", "عمر", "يوسف", "إبراهيم", "عبد الله",
    "فارس", "سامر", "وليد", "طارق", "رامي", "هيثم", "باسل", "وسام", "غسان", "نزار"
]

for i in range(300):
    first_name = random.choice(driver_names)
    last_name = random.choice(["العلي", "الأحمد", "الحسن", "الخطيب", "الشيخ", "العمر"])
    driver = Driver.objects.create(
        driver_name=f"{first_name} {last_name}",
        phone_number=f"09{random.randint(10000000, 99999999)}",
        license_number=f"LKA{random.randint(100000, 999999)}"
    )
    drivers.append(driver)
    
    # إنشاء مفتاح دخول لكل سائق
    access_code = f"{random.randint(1000, 9999)}"
    DriverAccessKey.objects.create(
        driver=driver,
        access_code=access_code,
        is_active=True
    )

print(f"✅ تم إنشاء {len(drivers)} سائق\n")

# ===== 4. إنشاء 300 باص =====
print("🚌 إنشاء 300 باص...")
buses = []
for i in range(300):
    # توزيع الباصات على الخطوط بشكل عشوائي
    assigned_line = random.choice(lines) if random.random() > 0.1 else None  # 90% مكلفة بخطوط
    assigned_driver = drivers[i]
    
    bus = Bus.objects.create(
        bus_number=f"BUS-{i+1:03d}",
        license_plate=f"{random.choice(['أ', 'ب', 'د', 'ه', 'و'])}{random.randint(10000, 99999)}",
        capacity=random.choice([30, 40, 50, 60]),
        bus_line=assigned_line,
        driver=assigned_driver
    )
    
    # ربط الباص بالسائق
    assigned_driver.assigned_bus = bus
    assigned_driver.save()
    
    buses.append(bus)
    
    if (i + 1) % 50 == 0:
        print(f"   ✓ تم إنشاء {i+1} باص")

print(f"✅ تم إنشاء {len(buses)} باص\n")

# ===== 5. إحصائيات =====
print("=" * 60)
print("📊 ملخص البيانات المُنشأة:")
print("=" * 60)
print(f"🚌 الباصات: {Bus.objects.count()}")
print(f"   - نشطة (مكلفة بخطوط): {Bus.objects.filter(bus_line__isnull=False).count()}")
print(f"   - متوقفة (بدون خطوط): {Bus.objects.filter(bus_line__isnull=True).count()}")
print(f"\n🛣️  الخطوط: {BusLine.objects.count()}")
print(f"📍 المحطات: {BusStop.objects.count()}")
print(f"👨‍✈️ السائقون: {Driver.objects.count()}")
print(f"🔑 مفاتيح الدخول: {DriverAccessKey.objects.count()}")
print("=" * 60)

# ===== 6. أمثلة لكلمات سر السائقين =====
print("\n🔐 أمثلة على بيانات الدخول (أول 5 سائقين):")
print("-" * 60)
for access_key in DriverAccessKey.objects.all()[:5]:
    driver = access_key.driver
    bus = driver.assigned_bus
    print(f"السائق: {driver.driver_name}")
    print(f"   كود الدخول: {access_key.access_code}")
    print(f"   الباص: {bus.license_plate} ({bus.bus_number})")
    print(f"   الخط: {bus.bus_line.route_name if bus.bus_line else 'بدون خط'}")
    print()

print("=" * 60)
print("✅ تم إنشاء جميع البيانات بنجاح!")
print("🚀 يمكنك الآن اختبار الـ workflow في n8n")
print("=" * 60)
