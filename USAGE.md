# 📖 دليل استخدام موقع تلخيص النصوص العربية
# Arabic Text Summarizer - Usage Guide

---

## 🚀 تشغيل التطبيق | Running the Application

### المتطلبات | Prerequisites
- Python 3.10+
- Node.js 20+ (or Bun)
- CUDA-compatible GPU (recommended)

---

## الخطوة 1: تشغيل الخادم الخلفي | Step 1: Start Backend Server

افتح Terminal الأول وقم بتنفيذ:
Open the first terminal and run:

```bash
cd /home/crop/Desktop/thabet/nlp-project-demo-check/backend
source venv/bin/activate
python run.py
```

انتظر حتى ترى:
Wait until you see:
```
✅ API ready!
INFO:     Uvicorn running on http://0.0.0.0:8000
```

> ⚠️ عند أول استخدام، سيتم تحميل النماذج (Whisper + Qwen) وقد يستغرق ذلك بضع دقائق.
> On first use, models (Whisper + Qwen) will be downloaded, which may take a few minutes.

---

## الخطوة 2: تشغيل الواجهة الأمامية | Step 2: Start Frontend

افتح Terminal الثاني وقم بتنفيذ:
Open the second terminal and run:

```bash
cd /home/crop/Desktop/thabet/nlp-project-demo-check
bun run dev
```

أو باستخدام npm:
Or using npm:
```bash
npm run dev
```

انتظر حتى ترى:
Wait until you see:
```
VITE v7.x.x ready in xxx ms
➜ Local: http://localhost:8080/
```

---

## الخطوة 3: فتح التطبيق | Step 3: Open the Application

افتح المتصفح وانتقل إلى:
Open your browser and go to:

**http://localhost:8080**

---

## 🎯 كيفية الاستخدام | How to Use

### 1. تلخيص النصوص | Text Summarization

1. **اختر نوع التلخيص:**
   - 📝 **مفصل** - ملخص شامل ومفصل
   - 📄 **قصير** - ملخص موجز في جملتين
   - 📋 **نقاط** - قائمة نقطية بالأفكار الرئيسية

2. **أدخل النص:**
   - الصق النص العربي في حقل الإدخال (30 كلمة على الأقل)
   - أو استخدم الميكروفون للتسجيل الصوتي

3. **اضغط إرسال:**
   - سيظهر الملخص تدريجياً (streaming)

### 2. التسجيل الصوتي | Voice Recording

1. اضغط على أيقونة 🎤 الميكروفون
2. تحدث بالعربية
3. اضغط مرة أخرى لإيقاف التسجيل
4. سيتم تحويل الصوت إلى نص تلقائياً

### 3. رفع ملف صوتي | Upload Audio File

1. اضغط على أيقونة 📤 الرفع
2. اختر ملف صوتي (WAV, MP3, M4A, WebM, OGG, FLAC)
3. اضغط "تحويل" لتحويله إلى نص

### 4. المحادثة | Chat Mode

1. اختر وضع "محادثة" 💬
2. اطرح أسئلة حول الملخص
3. مثال: "اجعله أقصر" أو "اشرح النقطة الأولى"

---

## 📁 هيكل المشروع | Project Structure

```
nlp-project-demo-check/
├── backend/                 # الخادم الخلفي (FastAPI)
│   ├── app/
│   │   ├── services/
│   │   │   ├── summarizer_service.py  # خدمة التلخيص
│   │   │   └── whisper_service.py     # خدمة تحويل الصوت
│   │   └── routers/
│   ├── run.py               # نقطة بدء الخادم
│   └── venv/                # البيئة الافتراضية
├── src/                     # الواجهة الأمامية (React)
│   ├── components/
│   ├── pages/
│   └── lib/api.ts           # واجهة API
└── USAGE.md                 # هذا الملف
```

---

## 🔧 استكشاف الأخطاء | Troubleshooting

### الخطأ: "تعذر الاتصال بالخادم"
**الحل:** تأكد من تشغيل الخادم الخلفي أولاً (الخطوة 1)

### الخطأ: "CUDA out of memory"
**الحل:** أغلق التطبيقات الأخرى التي تستخدم GPU

### الخطأ: "النص قصير جداً"
**الحل:** أدخل 30 كلمة على الأقل للتلخيص

### بطء التحميل الأول
**طبيعي:** تحميل النماذج يستغرق 1-2 دقيقة في المرة الأولى

---

## 🛑 إيقاف التطبيق | Stopping the Application

1. في كل Terminal، اضغط `Ctrl + C`
2. أو أغلق نوافذ Terminal

---

## 📊 المواصفات التقنية | Technical Specs

| المكون | التقنية |
|--------|---------|
| الواجهة الأمامية | React + TypeScript + Vite + Tailwind |
| الخادم الخلفي | Python + FastAPI + Uvicorn |
| نموذج التلخيص | Qwen2.5-7B-Instruct + LoRA (8-bit) |
| نموذج الصوت | Whisper Large V3 Turbo (Arabic fine-tuned) |
| قاعدة البيانات | SQLite |

---

**تم إنشاء هذا الدليل في:** فبراير 2026
