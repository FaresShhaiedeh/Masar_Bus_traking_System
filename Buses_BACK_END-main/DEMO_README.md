# 🚌 Bus Movement Demo - خط الدائري الشمالي

## 📋 الوصف
سكريبت لمحاكاة حركة باص على خط الدائري الشمالي بشكل واقعي

## ✅ الميزات
- ✨ حركة سلسة بين 10 محطات
- 📡 بث مباشر عبر WebSocket
- ⚡ سرعة قابلة للتعديل (35 كم/س)
- 🔄 تحديثات كل 3 ثواني
- 📊 حساب المسافة والوقت بدقة

## 🚀 التشغيل

### 1. تأكد من تشغيل السيرفر
```bash
cd Buses_BACK_END-main
daphne -b 0.0.0.0 -p 8000 BusTrackingSystem.asgi:application
```

### 2. شغّل الديمو
```bash
cd Buses_BACK_END-main
python demo_bus_movement.py
```

## 📍 المحطات (10 محطات)
1. دوار الزراعة
2. سبيرو ، جامعة
3. مشفى ، جامعة
4. جامعة
5. جامعة (نفق طويل)
6. جنائية
7. ضاحية
8. ضاحية بوقا
9. مدارس
10. دوار الثورة

## 🔧 الإعدادات

### تغيير السرعة
في السطر الأخير من `main()`:
```python
run_demo(line, stops, bus, speed_kmh=35, update_interval=3)
                              ^^^^^^^^  ^^^^^^^^^^^^^^^^
                              السرعة    وقت التحديث
```

### تغيير عدد المحطات
في دالة `get_line_stops()`:
```python
if len(stop_list) > 10:
    stop_list = stop_list[:10]  # عدّل هالرقم
```

## 📱 عرض في التطبيق

### تأكد من:
1. ✅ السيرفر شغال على `0.0.0.0:8000`
2. ✅ IP Address صحيح في التطبيق
3. ✅ التطبيق متصل بالـ WebSocket
4. ✅ نفس الشبكة Wi-Fi

### IP Address
احصل على IP:
```bash
ipconfig
# ابحث عن IPv4 Address
```

في التطبيق، غيّر:
```dart
final wsUrl = 'ws://192.168.x.x:8000/ws/bus-locations/';
```

## 🎯 البيانات المرسلة

```json
{
  "type": "bus_location_update",
  "data": {
    "bus_id": 3,
    "license_plate": "123",
    "latitude": 35.525212,
    "longitude": 35.797395,
    "speed": 35,
    "current_speed": 35,
    "line_id": 3,
    "line_name": "دائري شمالي",
    "timestamp": "2026-01-23T21:38:33.123456",
    "is_active": true
  }
}
```

## ⏹️ الإيقاف
اضغط `Ctrl+C` في Terminal

## 🐛 استكشاف الأخطاء

### الباص ما عم يظهر في التطبيق؟
1. تحقق من الـ WebSocket في logs التطبيق
2. تأكد من IP Address صحيح
3. تأكد من السيرفر شغال
4. اعمل Hot Reload للتطبيق

### البرودكاست ما عم يشتغل؟
```bash
# في terminal السيرفر، شوف logs:
# لازم تشوف: "WebSocket connected for user: ..."
```

## 📊 Output Example
```
============================================================
🚌 Bus Movement Demo - Dائري Shamali Line
============================================================

✅ Found line: دائري شمالي (ID: 3)
✅ Found 19 stops
📌 Limited to 10 stops for demo
✅ Using existing bus: 123 (ID: 3)

📋 Route stops:
   1. دوار الزراعة
   2. سبيرو ، جامعة
   ...

🔄 Iteration #1 - 21:38:33
📍 From: دوار الزراعة
📍 To:   سبيرو ، جامعة
   Distance: 227m
   Updates: 7
   📡 Broadcasted: Bus 3 at (35.525212, 35.797395)
   ✅ Step 1/8 (0%): (35.525212, 35.797395)
   ...
```

## 💡 نصائح
- استخدم سرعة أبطأ للتجربة (مثلاً 20 كم/س)
- قلّل `update_interval` لحركة أنعم (مثلاً 2 ثانية)
- راقب logs السيرفر للتأكد من البرودكاست
- استخدم التطبيق والـ Dashboard معاً للمقارنة
