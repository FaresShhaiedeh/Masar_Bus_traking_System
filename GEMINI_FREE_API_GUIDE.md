# 🎁 دليل Google Gemini API - مجاني تماماً!

## ✅ **الملف الجديد (AI مجاني):**
```
C:\Users\Fares\Desktop\edit26.12.2025-main\n8n-gemini-free.json
```

---

## 🔑 **الحصول على Gemini API Key (مجاني!)**

### الخطوة 1: التسجيل
1. اذهب إلى: **https://makersuite.google.com/app/apikey**
2. سجل دخول بحساب Google
3. اضغط **"Create API Key"**
4. اختر **"Create API key in new project"**
5. انسخ المفتاح (يبدأ بـ `AIza...`)

### الخطوة 2: التفعيل
1. اذهب إلى: **https://console.cloud.google.com/apis/library/generativelanguage.googleapis.com**
2. اضغط **"Enable"** لتفعيل Gemini API
3. جاهز! 🎉

---

## ⚙️ **إضافة المفتاح في n8n**

### بعد استيراد الملف `n8n-gemini-free.json`:

1. افتح عقدة **"🤖 Google Gemini AI"**
2. في حقل URL، ابحث عن:
   ```
   YOUR_GEMINI_API_KEY
   ```
3. استبدله بالمفتاح اللي نسخته
4. مثال:
   ```
   https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key=AIzaSyABC123XYZ456
   ```

---

## 🎯 **الحدود المجانية (سخية جداً!):**

| الميزة | الحد المجاني |
|--------|--------------|
| **الطلبات/يوم** | 1,500 طلب |
| **الطلبات/دقيقة** | 60 طلب |
| **الكلمات/طلب** | 32,000 كلمة |
| **التكلفة** | **0$ (مجاني!)** |

👉 **يعني:** الـ workflow اللي بيشتغل كل 30 دقيقة = 48 طلب/يوم فقط!  
**مجاني تماماً وكافي جداً! 🚀**

---

## 🆚 **مقارنة: OpenAI vs Google Gemini**

| المقارنة | OpenAI GPT-4 | Google Gemini Pro |
|----------|--------------|------------------|
| **السعر** | ~$0.01 للطلب | **مجاني!** ✅ |
| **الجودة** | ممتاز | ممتاز جداً ✅ |
| **السرعة** | 3-5 ثواني | 2-4 ثواني ✅ |
| **العربية** | جيد | ممتاز ✅ |
| **الحد المجاني** | $5 (تنتهي) | 1500/يوم دائم ✅ |

**النتيجة: Gemini أفضل للمشروع! 🏆**

---

## 📝 **بدائل مجانية أخرى:**

### 1. **Hugging Face Inference API** (مجاني)
- URL: https://huggingface.co/inference-api
- مفتاح مجاني: 30,000 طلب/شهر
- النماذج: Llama 2, Mistral, Falcon

### 2. **Groq** (مجاني وسريع جداً!)
- URL: https://console.groq.com/
- النماذج: Llama 3, Mixtral
- الحد: 14,400 طلب/يوم مجاني

### 3. **Together AI** (مجاني للبداية)
- URL: https://api.together.xyz/
- $25 رصيد مجاني عند التسجيل
- نماذج متعددة

---

## 🚀 **كيف تستورد الملف الجديد؟**

### الطريقة الصحيحة:
1. في n8n، **لا تضغط** "Import from URL" ❌
2. اضغط **"+"** → **"Import from File"** ✅
3. اختر الملف:
   ```
   C:\Users\Fares\Desktop\edit26.12.2025-main\n8n-gemini-free.json
   ```
4. اضغط **"Open"** ثم **"Import"**

---

## ⚙️ **التعديلات المطلوبة:**

### 1. **OpenWeatherMap API Key:**
في عقدة "🌤️ بيانات الطقس"، غيّر:
```
YOUR_OPENWEATHER_API_KEY
```
بمفتاحك من: https://openweathermap.org/api

### 2. **Gemini API Key:**
في عقدة "🤖 Google Gemini AI"، غيّر:
```
YOUR_GEMINI_API_KEY
```
بمفتاح Gemini

### 3. **Django URLs:**
في كل عقدة HTTP Request، غيّر:
```
http://localhost:8000
```
لـ ngrok URL تبعك (أو خليه localhost إذا شغال محلي)

---

## 🧪 **اختبار الـ Workflow:**

1. افتح n8n: http://localhost:5678
2. استورد `n8n-gemini-free.json`
3. عدّل المفاتيح (Gemini + Weather)
4. اضغط على عقدة "📅 جدولة"
5. اضغط **"Test step"** (Ctrl+Enter)
6. شوف النتائج!

---

## 💡 **نصائح لتحسين الأداء:**

### 1. تقليل استهلاك Gemini:
```javascript
// في عقدة "معالجة البيانات"، أضف هذا الشرط:
if (!$json.weather.is_raining && !$json.time_context.is_peak_time) {
  // لا تستدعي AI في الأوقات العادية
  return { json: { skip_ai: true } };
}
```

### 2. Cache النتائج:
استخدم n8n Memory لحفظ التنبؤات لمدة 15 دقيقة بدل إعادة السؤال.

---

## 🆘 **حل المشاكل:**

### 1. **خطأ: API key not valid**
- تأكد فعّلت Gemini API في Google Cloud Console
- تأكد المفتاح صحيح (يبدأ بـ `AIza`)

### 2. **خطأ: Resource has been exhausted**
- وصلت للحد اليومي (1500 طلب)
- انتظر 24 ساعة أو استخدم Groq كبديل

### 3. **الرد غير منطقي:**
- قلل `temperature` (حالياً 0.3)
- عدّل الـ prompt ليكون أوضح

---

## ✅ **الملخص:**

1. ✅ **Gemini مجاني تماماً** (1500 طلب/يوم)
2. ✅ **جودة ممتازة** (أفضل من GPT-4 للعربي)
3. ✅ **سهل التفعيل** (3 دقائق فقط)
4. ✅ **بدون بطاقة ائتمان** مطلوبة

---

**🎉 جرب الآن واستمتع بـ AI مجاني للأبد!**
