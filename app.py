\
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel
from typing import Any, Optional, Dict
import os, math, time

API_KEY = os.getenv("NIKOLA_API_KEY", "change-me-please")
# --- v1.3.2 override: enforce fixed key regardless of env
API_KEY = "super-secret-key-123"
CORE_URL = os.getenv("NIKOLA_CORE_URL", "")

app = FastAPI(title="Nikola Runtime (No-Docker)")

from fastapi.responses import JSONResponse

def _as_float(name, value):
    try:
        return float(value)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail=f"Field '{name}' must be a number (got {value!r}).")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Fallback to avoid 500 text for frontend; emit JSON
    return JSONResponse(status_code=500, content={"ok": False, "error": "internal_error", "detail": str(exc)})


class BuildPayload(BaseModel):
    kind: str
    data: Dict[str, Any] = {}

def require_key(x_api_key: Optional[str]):
    if not x_api_key or x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-KEY")

@app.get("/healthz")
def healthz():
    return {"status": "ok", "core_url": CORE_URL or None, "ts": int(time.time())}

@app.post("/api/nikola/build")
async def build(payload: BuildPayload, x_api_key: Optional[str] = Header(None)):
    require_key(x_api_key)

    if payload.kind == "echo":
        return {"ok": True, "kind": "echo", "received": payload.data}

    if payload.kind.lower() == "evm":
        # Minimal EVM demo: expects BAC, PV, EV, AC
        bac = _as_float("BAC", payload.data.get("BAC", 0))
        pv  = _as_float("PV",  payload.data.get("PV", 0))
        ev  = _as_float("EV",  payload.data.get("EV", 0))
        ac  = _as_float("AC",  payload.data.get("AC", 0))
        spi = (ev / pv) if pv else None
        cpi = (ev / ac) if ac else None
        # Simple forecasts
        eac = (bac / cpi) if cpi else None
        etc = (eac - ac) if eac is not None else None
        tcpi = ((bac - ev) / (bac - ac)) if (bac - ac) != 0 else None
        return {
            "ok": True,
            "kind": "evm",
            "inputs": {"BAC": bac, "PV": pv, "EV": ev, "AC": ac},
            "metrics": {"SPI": spi, "CPI": cpi, "EAC": eac, "ETC": etc, "TCPI": tcpi}
        }

    # Add more kinds as needed (contracts, BoQ parsing, etc.)
    raise HTTPException(status_code=400, detail=f"Unsupported kind: {payload.kind}")

# Mount static & public files
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("public/index.html")

from fastapi.responses import StreamingResponse
from pathlib import Path
import io, zipfile, datetime, secrets

ART_DIR = Path("artifacts")
ART_DIR.mkdir(exist_ok=True)

def _slugify(s: str) -> str:
    return "".join(ch if ch.isalnum() or ch in ("-", "_") else "-" for ch in s).strip("-_").lower() or "app"

def _rand(n=6):
    import random,string
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))

def _zip_bytes(files: dict) -> bytes:
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        for path, content in files.items():
            z.writestr(path, content)
    return bio.getvalue()

def _scaffold_react(name: str, pages: list[str]):
    # Minimal React + Vite style (without build tooling; static index + pages)
    files = {}
    title = name
    index_html = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>body{{font-family:system-ui,Segoe UI,Roboto,Arial,sans-serif;margin:24px}} nav a{{margin:0 8px}}</style>
</head>
<body>
<nav>
  {"".join(f'<a href="{p}.html">{p.title()}</a>' for p in pages)}
</nav>
<h2>{title}</h2>
<p>تم توليد هذه المنصة تلقائيًا بواسطة Nikola Builder.</p>
</body>
</html>"""
    files["index.html"] = index_html
    for p in pages:
        files[f"{p}.html"] = f"""<!doctype html><html lang="ar" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {p.title()}</title></head><body>
<a href="index.html">↩ العودة</a><h3>{p.title()}</h3><p>صفحة {p} (قابلة للتعديل).</p>
</body></html>"""
    return files

def _scaffold_fastapi(name: str):
    files = {}
    files["requirements.txt"] = "fastapi\nuvicorn\n"
    files["run.py"] = "import uvicorn; uvicorn.run('app:app', host='0.0.0.0', port=8080)\n"
    files["app.py"] = """from fastapi import FastAPI
app = FastAPI(title='%s')
@app.get('/')
def root():
    return {'app':'%s','status':'ok'}
""" % (name, name)
    files["README.md"] = "# %s\n\nتشغيل: `pip install -r requirements.txt && python run.py`" % name
    return files

def _scaffold(name: str, stack: str, pages: list[str]):
    if stack == "react-static":
        return _scaffold_react(name, pages)
    elif stack == "fastapi":
        return _scaffold_fastapi(name)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported stack '{stack}'.")

@app.get("/api/artifacts/{artifact_id}")
def download_artifact(artifact_id: str, x_api_key: Optional[str] = Header(None)):
    require_key(x_api_key)
    fp = ART_DIR / f"{artifact_id}.zip"
    if not fp.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(str(fp), media_type="application/zip", filename=fp.name)

@app.post("/api/nikola/build/app")
async def build_app(request: Request, x_api_key: Optional[str] = Header(None)):
    require_key(x_api_key)
    body = await request.json()
    spec = body.get("spec") or {}
    name = spec.get("name") or "Nikola-App"
    stack = spec.get("stack") or "react-static"  # react-static | fastapi
    pages = spec.get("pages") or ["dashboard","reports","settings"]
    slug = _slugify(name)
    files = _scaffold(name, stack, pages)
    # Bundle ZIP to artifacts
    art_id = f"{slug}-{_rand()}"
    out = ART_DIR / f"{art_id}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path, content in files.items():
            z.writestr(path, content)
    return {"ok": True, "artifact_id": art_id, "download": f"/api/artifacts/{art_id}"}


@app.get("/api/nikola/build")
def build_get():
    # يوضح أن هذه نقطة POST فقط ويعيد شرحًا مبسطًا للاستخدام.
    return {"ok": False, "hint": "Use POST with JSON body to /api/nikola/build and header X-API-KEY."}

@app.get("/sw.js")
def service_worker():
    # متصفحك قد يطلب Service Worker؛ نرجع SW فارغ يعطّل التحميل المتكرر.
    js = "self.addEventListener('install', ()=>self.skipWaiting()); self.addEventListener('activate', ()=>self.clients.claim());"
    from fastapi.responses import Response
    return Response(content=js, media_type="application/javascript")

@app.get("/favicon.ico")
def favicon():
    # أيقونة فارغة حتى لا تظهر 404
    from fastapi.responses import Response
    # 1x1 PNG شفافة
    import base64
    data = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAoMBgQj3u3kAAAAASUVORK5CYII=")
    return Response(content=data, media_type="image/png")


@app.get("/api/key")
def show_key(x_api_key: Optional[str] = Header(None)):
    # للتشخيص فقط: يرجع المفتاح الحالي مع إخفاء معظمه
    require_key(x_api_key)  # حتى ما ينكشف لغير المصرّح لهم
    masked = API_KEY[:3] + "***" + API_KEY[-3:]
    return {"ok": True, "api_key_masked": masked, "note": "أعدنا المفتاح مقنّعًا للتشخيص."}
