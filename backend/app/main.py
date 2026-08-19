from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .config import APP_VERSION, DEVELOPER_EMAIL, LLM_PROVIDERS
from .errors import error_payload, unhandled_exception_handler
from .gitops import pull_latest, version_payload
from .llm.providers import LlmError, chat_completion
from .models import ChatRequest, LookupRequest, VehicleReport
from .orchestrator import run_lookup

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT / "frontend" / "dist"

app = FastAPI(title="אוטוסקופ", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(Exception, unhandled_exception_handler)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    payload = error_payload(
        title="בקשה לא תקינה",
        message="חסר שדה או ערך לא חוקי. בדקו לוחית/VIN ומדינה.",
        where="/api",
        exc=exc,
        context={"errors": exc.errors()},
        status_code=422,
    )
    return JSONResponse(status_code=422, content=payload)


@app.exception_handler(HTTPException)
async def http_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and detail.get("error"):
        return JSONResponse(status_code=exc.status_code, content=detail)
    payload = error_payload(
        title="הפעולה נכשלה",
        message=str(detail),
        where="/api",
        context={"http_status": exc.status_code},
        status_code=exc.status_code,
    )
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "brand": "אוטוסקופ", "developer_email": DEVELOPER_EMAIL, "version": APP_VERSION}


@app.get("/api/version")
async def app_version() -> dict:
    return version_payload()


@app.post("/api/update")
async def app_update() -> dict:
    return pull_latest()


@app.post("/api/restart")
async def app_restart() -> dict:
    marker = ROOT / "backend" / "app" / "main.py"
    marker.touch()
    return {"ok": True, "message": "השרת יטען מחדש. הממשק יתרענן עם אותה לוחית."}


@app.get("/api/providers")
async def providers() -> dict:
    return {
        key: {
            "label": spec["label"],
            "default_model": spec["default_model"],
            "auth": spec["auth"],
        }
        for key, spec in LLM_PROVIDERS.items()
    }


@app.post("/api/lookup", response_model=VehicleReport)
async def lookup(req: LookupRequest) -> VehicleReport:
    try:
        return await run_lookup(req)
    except Exception as exc:  # noqa: BLE001
        payload = error_payload(
            title="החיפוש נכשל",
            message=str(exc) or "איסוף המאגרים נקטע.",
            where="/api/lookup",
            exc=exc,
            context={"query": req.query, "country": req.country, "eu_country": req.eu_country},
            status_code=502,
        )
        raise HTTPException(status_code=502, detail=payload) from exc


@app.post("/api/chat")
async def chat(req: ChatRequest) -> dict[str, str]:
    try:
        report = await run_lookup(
            LookupRequest(
                query=req.query,
                country=req.country,
                eu_country=req.eu_country,
                language=req.language,
            )
        )
    except Exception as exc:  # noqa: BLE001
        payload = error_payload(
            title="לא ניתן לטעון את דוח הרכב לשיחה",
            message=str(exc),
            where="/api/chat",
            exc=exc,
            context={"query": req.query, "provider": req.settings.provider, "model": req.settings.model},
            status_code=502,
        )
        raise HTTPException(status_code=502, detail=payload) from exc

    system = report.prompt
    messages = [{"role": "system", "content": system}]
    for item in req.history[-12:]:
        role = item.get("role") or "user"
        if role in {"user", "assistant"}:
            messages.append({"role": role, "content": item.get("content") or ""})
    messages.append({"role": "user", "content": req.message or "נתח את הרכב לפי הדוח."})
    try:
        text = await chat_completion(
            provider=req.settings.provider,
            api_key=req.settings.api_key,
            model=req.settings.model,
            messages=messages,
            base_url=req.settings.base_url,
        )
    except LlmError as exc:
        payload = error_payload(
            title="ספק ה-LLM החזיר שגיאה",
            message=str(exc),
            where="/api/chat",
            exc=exc,
            context={
                "provider": req.settings.provider,
                "model": req.settings.model,
                "has_key": bool(req.settings.api_key),
            },
            status_code=400,
        )
        raise HTTPException(status_code=400, detail=payload) from exc
    except Exception as exc:  # noqa: BLE001
        payload = error_payload(
            title="שגיאה לא צפויה בשיחת LLM",
            message=str(exc),
            where="/api/chat",
            exc=exc,
            context={"provider": req.settings.provider, "model": req.settings.model},
            status_code=500,
        )
        raise HTTPException(status_code=500, detail=payload) from exc
    return {"reply": text, "prompt": system}


@app.post("/api/prompt")
async def prompt_only(req: LookupRequest) -> dict[str, str]:
    try:
        report = await run_lookup(req)
    except Exception as exc:  # noqa: BLE001
        payload = error_payload(
            title="יצירת הפרומפט נכשלה",
            message=str(exc),
            where="/api/prompt",
            exc=exc,
            context={"query": req.query},
            status_code=502,
        )
        raise HTTPException(status_code=502, detail=payload) from exc
    return {"prompt": report.prompt}


if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    async def spa(path: str):
        file = FRONTEND_DIST / path
        if path and file.exists() and file.is_file():
            return FileResponse(file)
        index = FRONTEND_DIST / "index.html"
        if index.exists():
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="הדף לא נמצא")
