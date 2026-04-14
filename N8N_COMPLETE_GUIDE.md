# 🚀 دليل التشغيل الكامل - Workflow الذكاء الاصطناعي

## 📁 الملف الجديد (المصلح):
```
C:\Users\Fares\Desktop\edit26.12.2025-main\n8n-ai-workflow-fixed.json
```

---

## 🎯 الخطوة 1: تثبيت n8n

### أ) تثبيت n8n عبر npm:
```bash
npm install -g n8n
```

### ب) تشغيل n8n:
```bash
n8n start
```

### ج) فتح الواجهة:
افتح المتصفح على: **http://localhost:5678**

---

## 🎯 الخطوة 2: استيراد الـ Workflow

1. في واجهة n8n، اضغط على **"+"** (زر جديد) في الأعلى
2. اختر: **"Import from File"**
3. حدد الملف: `n8n-ai-workflow-fixed.json`
4. اضغط **"Import"**

✅ **الآن سترى 17 عقدة مترابطة بشكل صحيح!**

---

## 🎯 الخطوة 3: إعداد المفاتيح (Credentials)

### 🔑 **1. OpenWeatherMap API (مجاني)**

#### الحصول على المفتاح:
1. اذهب إلى: https://openweathermap.org/api
2. اضغط **"Sign Up"** (التسجيل مجاني)
3. بعد التسجيل، اذهب إلى: **API Keys**
4. انسخ الـ API Key

#### إضافته في n8n:
1. افتح عقدة **"🌤️ بيانات الطقس"**
2. في حقل URL، غيّر:
   ```
   YOUR_OPENWEATHER_API_KEY
   ```
   إلى المفتاح اللي نسخته
3. مثال:
   ```
   https://api.openweathermap.org/data/2.5/weather?q=Latakia,SY&units=metric&lang=ar&appid=abc123xyz456
   ```

---

### 🔑 **2. OpenAI API (الذكاء الاصطناعي)**

#### الحصول على المفتاح:
1. اذهب إلى: https://platform.openai.com/
2. سجل حساب جديد
3. اذهب إلى: **API Keys** → **Create new secret key**
4. انسخ المفتاح (يبدأ بـ `sk-...`)

💡 **تكلفة تقريبية:** 0.01$ لكل تشغيل (رخيص جداً)

#### إضافته في n8n:
1. في n8n، اذهب إلى: **Settings** (⚙️) → **Credentials**
2. اضغط **"New Credential"**
3. ابحث عن: **"OpenAI API"**
4. أدخل:
   - **API Key:** المفتاح اللي نسخته
   - **Organization ID:** (اختياري - اتركه فاضي)
5. اضغط **"Save"**

#### ربطه بالعقدة:
1. افتح عقدة **"🤖 الذكاء الاصطناعي"**
2. في حقل **"Credential to connect with"**
3. اختر الـ credential اللي أنشأته

---

### 🔑 **3. تعديل URLs للباك إند Django**

في كل عقدة HTTP Request، غيّر:
```
http://localhost:8000
```

**إذا كنت تستخدم ngrok:**
```
https://your-ngrok-url.ngrok-free.dev
```

**العقد اللي لازم تغيرها:**
- 🚌 الباصات النشطة
- 🛣️ خطوط الباصات
- 📍 سجل المواقع
- 📤 إرسال للباك إند
- 📲 إشعار السائقين
- 🚑 نشر باصات دعم

---

## 🎯 الخطوة 4: فهم الـ Workflow

### 📊 **سير العمل:**

#### **الجزء الأول: التنبؤ التلقائي (كل 30 دقيقة)**

```
📅 جدولة
  ↓
  ├─→ 🌤️ الطقس
  ├─→ 🚌 الباصات
  ├─→ 🛣️ الخطوط
  └─→ 📍 السجلات
       ↓
    🔗 دمج البيانات
       ↓
    ⚙️ معالجة
       ↓
    🤖 الذكاء الاصطناعي (يحلل ويعطي توصيات)
       ↓
    📋 توليد الأوامر
       ↓
       ├─→ 📤 إرسال للباك إند
       └─→ ❓ هل نحتاج باصات؟
              ↓ (نعم)
           🔍 البحث عن سائقين
              ↓
           📲 إشعار السائقين
```

#### **الجزء الثاني: البلاغات الفورية (Webhook)**

```
🗣️ Webhook (بلاغ من راكب)
   ↓
⚡ معالجة البلاغ
   ↓
🚨 يحتاج دعم؟
   ↓ (نعم)
🚑 نشر باصات دعم
```

---

## 🎯 الخطوة 5: اختبار الـ Workflow

### أ) **اختبار يدوي:**

1. اضغط على عقدة **"📅 جدولة كل 30 دقيقة"**
2. اضغط **"Test step"** أو **Ctrl+Enter**
3. راقب البيانات تتدفق بين العقد
4. تأكد من وصول البيانات لآخر عقدة

### ب) **اختبار الـ Webhook:**

1. افتح عقدة **"🗣️ Webhook: بلاغات الركاب"**
2. اضغط **"Listen for Test Event"**
3. انسخ الـ URL اللي بيطلع (مثلاً: `http://localhost:5678/webhook-test/crowdsource-report`)
4. افتح **Postman** أو أي أداة HTTP
5. أرسل POST request:

```json
POST http://localhost:5678/webhook-test/crowdsource-report
Content-Type: application/json

{
  "bus_stop_id": 5,
  "bus_stop_name": "محطة الشهبندر",
  "congestion_level": "high",
  "user_id": "user_123"
}
```

6. شوف النتيجة في n8n

---

## 🎯 الخطوة 6: تفعيل الـ Workflow

1. في أعلى الشاشة، **فعّل زر "Active"** ✅
2. الآن الـ Workflow شغال تلقائي كل 30 دقيقة!

---

## 🎯 الخطوة 7: إضافة Endpoints في Django

الـ Workflow يحتاج هذه الـ Endpoints:

### 📝 **ملف: `bus_tracking/views.py`**

أضف في آخر الملف:

```python
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.utils import timezone

@api_view(['POST'])
@permission_classes([AllowAny])
def n8n_predictions_webhook(request):
    """استقبال تنبؤات n8n"""
    data = request.data
    
    # يمكنك حفظ البيانات في model جديد
    # أو طباعتها للتجربة
    print("📊 n8n Predictions:", data)
    
    return Response({
        'status': 'success',
        'message': 'تم استلام التنبؤات',
        'timestamp': timezone.now()
    })

@api_view(['POST'])
@permission_classes([AllowAny])
def send_driver_notification(request):
    """إرسال إشعار لسائق"""
    driver_id = request.data.get('driver_id')
    message = request.data.get('message')
    
    print(f"📲 إشعار للسائق {driver_id}: {message}")
    
    # هنا يمكنك إرسال WebSocket أو Firebase notification
    
    return Response({'status': 'notification_sent'})

@api_view(['POST'])
@permission_classes([AllowAny])
def emergency_dispatch(request):
    """نشر باصات دعم طوارئ"""
    stop_id = request.data.get('bus_stop_id')
    buses_needed = request.data.get('backup_buses_needed', 1)
    
    print(f"🚑 طوارئ: مطلوب {buses_needed} باص للموقف {stop_id}")
    
    return Response({
        'status': 'dispatched',
        'buses_sent': buses_needed
    })
```

---

### 📝 **ملف: `bus_tracking/urls.py`**

أضف هذه الـ URLs:

```python
from . import views

urlpatterns = [
    # ... الـ URLs الموجودة ...
    
    # n8n Webhooks
    path('api/webhooks/n8n-predictions/', views.n8n_predictions_webhook),
    path('api/driver-notifications/send/', views.send_driver_notification),
    path('api/emergency-dispatch/', views.emergency_dispatch),
]
```

---

### 🔄 **تطبيق التعديلات:**

```bash
# في مجلد Django
python manage.py runserver
```

---

## 🎯 الخطوة 8: مراقبة الأداء

### في n8n:
1. اذهب إلى: **Executions** (في القائمة الجانبية)
2. شوف:
   - ✅ Successful executions
   - ❌ Failed executions
   - ⏱️ وقت التنفيذ

### في Django:
شوف الـ terminal اللي شغال فيه Django، بتطلع:
```
📊 n8n Predictions: {...}
📲 إشعار للسائق 1: ...
🚑 طوارئ: مطلوب 2 باص للموقف 5
```

---

## 🎯 الخطوة 9: استخدام Webhook من تطبيق Flutter

في تطبيق الراكب، أضف زر "بلاغ ازدحام":

```dart
// في ملف Dart
Future<void> reportCongestion(String stopId, String level) async {
  final url = 'http://localhost:5678/webhook/crowdsource-report';
  
  final response = await http.post(
    Uri.parse(url),
    headers: {'Content-Type': 'application/json'},
    body: jsonEncode({
      'bus_stop_id': stopId,
      'bus_stop_name': 'محطة الشهبندر',
      'congestion_level': level, // 'low', 'medium', 'high', 'critical'
      'user_id': 'user_123'
    }),
  );
  
  print('Report sent: ${response.statusCode}');
}
```

---

## ✅ خلصنا! الآن عندك:

1. ✅ **Workflow ذكاء اصطناعي** كامل
2. ✅ **توصيلات صحيحة** بين العقد
3. ✅ **تنبؤات تلقائية** كل 30 دقيقة
4. ✅ **استجابة فورية** لبلاغات الركاب
5. ✅ **إشعارات للسائقين** عبر Django

---

## 🆘 حل المشاكل:

### 1. **الذكاء الاصطناعي يرجع خطأ:**
- تأكد من OpenAI API Key صحيح
- تأكد عندك رصيد في حساب OpenAI
- جرب تقلل `maxTokens` من 2000 إلى 1000

### 2. **Django ما يستقبل البيانات:**
- تأكد Django شغال على `localhost:8000`
- تأكد أضفت الـ URLs الجديدة
- جرب `python manage.py runserver`

### 3. **Webhook ما يشتغل:**
- في n8n، شغل الـ workflow بوضع **Active**
- جرب الـ URL: `http://localhost:5678/webhook/crowdsource-report`

---

**🎉 يلا جرب وقلي كيف النتيجة!**
