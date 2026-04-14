# تحديث: تم تعديل n8n workflow

## ✅ التعديل الذي تم:

### المشكلة:
- Endpoint القديم: `/api/buses/active/active-buses/`
- يبحث عن باصات أرسلت موقعها في آخر 5 دقائق فقط
- البيانات الوهمية ما فيها مواقع

### الحل:
- Endpoint الجديد: `/api/buses/?bus_line__isnull=False`
- يرجع جميع الباصات المكلفة بخطوط (270 باص)
- يشتغل مع البيانات الوهمية مباشرة!

---

## 🔄 كيف تطبق التحديث:

### الطريقة 1: استورد الملف من جديد
1. احذف الـ workflow القديم من n8n
2. استورد `n8n-gemini-free.json` من جديد
3. ضيف المفاتيح (Gemini + Weather)

### الطريقة 2: عدّل يدوياً
1. افتح عقدة "🚌 الباصات النشطة"
2. غير الـ URL من:
   ```
   http://localhost:8000/api/buses/active/active-buses/
   ```
   لـ:
   ```
   http://localhost:8000/api/buses/?bus_line__isnull=False
   ```
3. Save

---

## ✅ الآن الـ workflow سيشتغل مع البيانات الوهمية!

اختبر من المتصفح:
```
http://localhost:8000/api/buses/?bus_line__isnull=False
```

يجب أن ترى قائمة بـ 270 باص! 🚌
