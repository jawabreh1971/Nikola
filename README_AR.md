# Nikola Runtime Pack — لا دوكر

## تشغيل سريع
1) فعّل بيئة بايثون (3.10+):
```bash
python -m venv .venv && . .venv/bin/activate   # على ويندوز: .venv\Scripts\activate
pip install -r requirements.txt
```
2) أنشئ ملف `.env` (انسخ من `.env.example`) وضع مفتاحك:
```
NIKOLA_API_KEY=your-secret
APP_PORT=8000
```
3) شغّل الخادم:
```bash
python run.py
```
أو:
```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

## اختبار سريع
صحة الخادم:
```bash
curl http://localhost:8000/healthz
```

طلب بناء (Echo):
```bash
curl -X POST http://localhost:8000/api/nikola/build   -H "Content-Type: application/json"   -H "X-API-KEY: your-secret"   -d '{"kind":"echo","data":{"msg":"hello"}}'
```

طلب EVM تجريبي:
```bash
curl -X POST http://localhost:8000/api/nikola/build   -H "Content-Type: application/json"   -H "X-API-KEY: your-secret"   -d '{"kind":"evm","data":{"BAC":100000,"PV":40000,"EV":35000,"AC":30000}}'
```

## الواجهة
- افتح: `http://localhost:8000/` ثم جرّب من المتصفح.

## ملاحظات
- إذا ظهر 400 عند `/api/nikola/build` فالمشكلة غالبًا:
  - غياب رأس `X-API-KEY` أو لا يساوي القيمة في `.env`.
  - الحقل `kind` أو `data` ناقص.
- يمكنك لاحقًا ربط `NIKOLA_CORE_URL` بخدمتكم الفعلية؛ حاليًا الاستخدام اختياري (Mock).


### ملاحظة v1.3.1
- `run.py` صار يقرأ `.env` تلقائيًا على ويندوز/ماك/لينكس (باستخدام python-dotenv). لا حاجة لاستخدام run.bat إلا إذا رغبت.


### ملاحظة v1.3.2
- المفتاح الآن ثابت داخل الكود: `super-secret-key-123` ويتقدم على أي قيمة من `.env`.
