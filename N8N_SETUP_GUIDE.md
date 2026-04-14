# 🚀 دليل تشغيل n8n Workflow - نظام التنبؤ الذكي للباصات

## 📋 المتطلبات الأساسية

### 1. تثبيت n8n
```bash
# عبر npm (الطريقة الموصى بها)
npm install -g n8n

# أو عبر Docker
docker run -it --rm \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```

### 2. تشغيل n8n
```bash
# تشغيل عادي
n8n start

# أو في وضع الـ Webhook (للاستماع للطلبات الخارجية)
n8n start --tunnel

# الوصول إلى واجهة n8n
# افتح المتصفح على: http://localhost:5678
```

---

## 🔐 إعداد Credentials (مفاتيح API)

قبل استخدام الـ Workflow، يجب إضافة هذه الـ Credentials في n8n:

### 1. OpenWeatherMap API
1. انتقل إلى: Settings → Credentials → New
2. اختر: `Query Auth`
3. اسم Credential: `OpenWeatherMap API`
4. أضف Parameter:
   - **Name:** `appid`
   - **Value:** `YOUR_OPENWEATHERMAP_API_KEY`

📌 **الحصول على API Key:**
- سجل في: https://openweathermap.org/api
- انتقل إلى: API Keys → Generate Key
- انسخ المفتاح والصقه في n8n

---

### 2. Django API Token Authentication
1. انتقل إلى: Settings → Credentials → New
2. اختر: `Header Auth`
3. اسم Credential: `Django API Token`
4. أضف Header:
   - **Name:** `Authorization`
   - **Value:** `Token YOUR_DJANGO_REST_FRAMEWORK_TOKEN`

📌 **الحصول على Django Token:**
```python
# في Django Shell
python manage.py shell

# أنشئ token للمستخدم Admin
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User

user = User.objects.get(username='admin')
token, created = Token.objects.get_or_create(user=user)
print(f"Your token: {token.key}")
```

---

### 3. OpenAI API (للذكاء الاصطناعي)
1. انتقل إلى: Settings → Credentials → New
2. اختر: `OpenAI API`
3. اسم Credential: `OpenAI API`
4. أضف:
   - **API Key:** `YOUR_OPENAI_API_KEY`
   - **Organization ID:** (اختياري)

📌 **الحصول على OpenAI Key:**
- سجل في: https://platform.openai.com/
- انتقل إلى: API Keys → Create new secret key
- انسخ المفتاح والصقه في n8n

💡 **بديل مجاني:** يمكن استخدام Google Gemini بدلاً من OpenAI:
- سجل في: https://makersuite.google.com/
- احصل على API Key مجاني
- في n8n، استبدل عقدة OpenAI بعقدة `Google Gemini`

---

### 4. SQL Server Connection (لقاعدة البيانات)
1. انتقل إلى: Settings → Credentials → New
2. اختر: `Microsoft SQL Server`
3. اسم Credential: `SQL Server BusTrackingDB`
4. أضف:
   - **Host:** `localhost\SQLEXPRESS`
   - **Database:** `BusTrackingDB`
   - **User:** (اتركه فارغاً إذا كنت تستخدم Windows Authentication)
   - **Password:** (اتركه فارغاً للـ Windows Auth)
   - **Port:** `1433`

---

## 📥 استيراد الـ Workflow

1. افتح n8n في المتصفح: http://localhost:5678
2. من القائمة الرئيسية، انقر: **Import from File**
3. اختر الملف: `n8n-bus-optimization-workflow.json`
4. انقر: **Import**

---

## ⚙️ تخصيص الـ Workflow

### 1. تحديث URLs للباك إند
في كل عقدة HTTP Request، قم بتحديث الـ URL:

**قبل:**
```
https://phenological-uncomplemented-jonie.ngrok-free.dev/api/buses/active/active-buses/
```

**بعد (استخدم الـ ngrok URL الخاص بك):**
```
https://YOUR-NGROK-URL.ngrok-free.dev/api/buses/active/active-buses/
```

أو إذا كنت تعمل محلياً:
```
http://localhost:8000/api/buses/active/active-buses/
```

---

### 2. تعديل جدولة الـ Workflow
افتح عقدة **"📅 جدولة كل 30 دقيقة"**:
- **كل 30 دقيقة:** `0 */30 * * * *`
- **كل ساعة:** `0 0 * * * *`
- **كل 15 دقيقة:** `0 */15 * * * *`
- **صباحاً فقط (6-9):** `0 0 6-9 * * *`
- **أوقات الذروة (7 ص، 2 م، 5 م):** `0 0 7,14,17 * * *`

---

### 3. تخصيص مدينتك (اللاذقية → مدينتك)
افتح عقدة **"🌤️ بيانات الطقس"**:
```javascript
// غيّر المدينة
"q": "Damascus,SY"  // أو "Aleppo,SY" أو أي مدينة أخرى
```

---

## 🧪 اختبار الـ Workflow

### 1. اختبار يدوي
1. افتح الـ Workflow في n8n
2. انقر على عقدة **"📅 جدولة كل 30 دقيقة"**
3. انقر: **Execute Node** (أو Ctrl+Enter)
4. راقب تدفق البيانات بين العقد
5. تحقق من النتائج في آخر عقدة

---

### 2. اختبار Webhook الخاص بالبلاغات
```bash
# أرسل طلب POST لاختبار بلاغ ازدحام
curl -X POST http://localhost:5678/webhook/crowdsource-report \
  -H "Content-Type: application/json" \
  -d '{
    "bus_stop_id": 5,
    "bus_stop_name": "محطة الشهبندر",
    "congestion_level": "high",
    "user_id": "user_123"
  }'
```

**المستويات المدعومة:**
- `low`: ازدحام قليل (لا إجراء)
- `medium`: ازدحام متوسط (باص واحد)
- `high`: ازدحام عالٍ (باصين)
- `critical`: ازدحام حرج (3 باصات دعم)

---

## 🚀 تفعيل الـ Workflow

1. بعد استيراد الـ Workflow، انقر على زر **"Activate"** في الأعلى
2. سيبدأ الـ Workflow بالعمل تلقائياً حسب الجدول المحدد
3. يمكنك مراقبة السجلات من: **Executions** في القائمة الجانبية

---

## 🛠️ إضافة Endpoints المطلوبة في Django

الـ Workflow يتطلب هذه الـ Endpoints (بعضها موجود، والبعض يجب إضافته):

### ✅ Endpoints الموجودة (جاهزة):
- `GET /api/buses/active/active-buses/`
- `GET /api/bus-lines/`
- `GET /api/location-logs/`

### ❌ Endpoints المطلوب إنشاؤها:

#### 1. استقبال تنبؤات n8n
```python
# bus_tracking/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

@api_view(['POST'])
@permission_classes([AllowAny])
def n8n_predictions_webhook(request):
    """استقبال خطة التوزيع من n8n"""
    data = request.data
    
    # حفظ التنبؤات في قاعدة البيانات
    # يمكنك إنشاء model جديد: BusPrediction
    # أو تحديث جداول موجودة
    
    return Response({
        'status': 'success',
        'message': 'تم استلام خطة التوزيع',
        'timestamp': timezone.now()
    })

# في urls.py
urlpatterns = [
    path('api/webhooks/n8n-predictions/', n8n_predictions_webhook),
]
```

---

#### 2. إرسال إشعارات للسائقين
```python
@api_view(['POST'])
@permission_classes([AllowAny])
def send_driver_notification(request):
    """إرسال إشعار لسائق محدد"""
    driver_id = request.data.get('driver_id')
    message = request.data.get('notification_message')
    
    # إرسال عبر WebSocket
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"driver_{driver_id}",
        {
            'type': 'driver_notification',
            'message': message,
            'priority': request.data.get('priority', 'normal'),
            'route_id': request.data.get('assigned_route_id')
        }
    )
    
    return Response({'status': 'notification_sent'})

# في urls.py
urlpatterns = [
    path('api/driver-notifications/send/', send_driver_notification),
]
```

---

#### 3. نظام الطوارئ لباصات الدعم
```python
@api_view(['POST'])
@permission_classes([AllowAny])
def emergency_dispatch(request):
    """إرسال باصات دعم لموقف مزدحم"""
    stop_id = request.data.get('bus_stop_id')
    buses_needed = request.data.get('backup_buses_needed', 1)
    
    # البحث عن أقرب باصات متاحة
    available_buses = Bus.objects.filter(
        bus_line__isnull=True  # باصات غير مخصصة لخط حالياً
    )[:buses_needed]
    
    # إشعار السائقين
    for bus in available_buses:
        # إرسال إشعار عبر WebSocket أو FCM
        pass
    
    return Response({
        'dispatched_buses': [b.license_plate for b in available_buses],
        'count': len(available_buses)
    })

# في urls.py
urlpatterns = [
    path('api/emergency-dispatch/', emergency_dispatch),
]
```

---

## 📊 تتبع الأداء

### 1. في n8n
- انتقل إلى: **Executions** في القائمة الجانبية
- راقب:
  - ✅ Successful executions (التشغيلات الناجحة)
  - ❌ Failed executions (الفشل)
  - ⏱️ Execution time (الوقت المستغرق)

### 2. في Django
أضف logging لتتبع استقبال البيانات:
```python
import logging
logger = logging.getLogger(__name__)

@api_view(['POST'])
def n8n_predictions_webhook(request):
    logger.info(f"[n8n] Received prediction: {request.data}")
    # ... باقي الكود
```

---

## 🔥 الميزات المتقدمة

### 1. دمج مع Telegram Bot
أضف عقدة **Telegram** في n8n لإرسال تقارير يومية:
```
عقدة جديدة → Telegram → Send Message
Chat ID: <your-telegram-chat-id>
Message: تقرير التوزيع اليومي: {{$json.ai_analysis}}
```

### 2. تخزين البيانات التاريخية
أضف عقدة **Spreadsheet** (Google Sheets) لحفظ التنبؤات:
```
عقدة جديدة → Google Sheets → Append
Spreadsheet ID: <your-sheet-id>
Sheet Name: Predictions
Data: {{$json}}
```

### 3. مراقبة الطقس القاسي
أضف شرط **IF** لاكتشاف الأمطار الغزيرة:
```javascript
// في عقدة IF
$json.weather.main === 'Rain' && $json.weather.rain['1h'] > 10
// إذا المطر أكثر من 10mm في الساعة، أرسل تنبيه طوارئ
```

---

## ❓ حل المشاكل الشائعة

### 1. خطأ: "Could not connect to API"
✅ **الحل:**
- تأكد أن Django يعمل على: `http://localhost:8000`
- تأكد أن ngrok يعمل وليس منتهي الصلاحية
- جرب استبدال `https://...ngrok-free.dev` بـ `http://localhost:8000`

### 2. خطأ: "Invalid credentials"
✅ **الحل:**
- راجع Credentials في n8n
- تأكد من صحة Token Django
- جرب إعادة إنشاء Token:
  ```bash
  python manage.py drf_create_token <username> --force
  ```

### 3. الذكاء الاصطناعي لا يرد JSON صحيح
✅ **الحل:**
- قلل `temperature` من 0.3 إلى 0.1 (أكثر دقة)
- أضف في System Prompt: "يجب أن يكون الرد JSON فقط بدون أي نص إضافي"

### 4. Webhook لا يستقبل البيانات
✅ **الحل:**
- تأكد أن n8n يعمل في وضع: `n8n start --tunnel`
- افتح Webhook في المتصفح للحصول على URL الصحيح
- جرب استخدام `ngrok` لفتح n8n للإنترنت

---

## 📚 مصادر إضافية

- **n8n Documentation:** https://docs.n8n.io/
- **Django REST Framework:** https://www.django-rest-framework.org/
- **OpenWeatherMap API:** https://openweathermap.org/api
- **n8n Community:** https://community.n8n.io/

---

## 📝 ملاحظات مهمة

1. ⚠️ **لا تشارك API Keys** في ملفات عامة أو GitHub
2. 🔒 استخدم **Environment Variables** لحفظ المفاتيح
3. 📊 راقب استهلاك API (OpenAI لديه حد يومي)
4. 🔄 اختبر الـ Workflow في بيئة تطوير قبل الإنتاج
5. 💾 احفظ نسخة احتياطية من Workflow بانتظام

---

## 🎯 الخطوات التالية

1. ✅ استيراد الـ Workflow
2. ✅ إعداد Credentials
3. ✅ إضافة Endpoints المطلوبة في Django
4. ✅ اختبار الـ Workflow يدوياً
5. ✅ تفعيل الجدولة التلقائية
6. ✅ دمج مع تطبيق Flutter (زر البلاغات)
7. ✅ مراقبة الأداء والتحسين المستمر

---

**🚀 الآن جاهز للانطلاق!**  
إذا واجهت أي مشكلة، تحقق من قسم "حل المشاكل الشائعة" أعلاه.
