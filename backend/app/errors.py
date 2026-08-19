from __future__ import annotations

import json
import traceback
import uuid
from typing import Any

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from .config import APP_VERSION, DEVELOPER_EMAIL

SECRET_KEYS = ("api_key", "authorization", "x-api-key", "password", "token", "secret")


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        loc = value.get("loc")
        sensitive_loc = False
        if isinstance(loc, (list, tuple)):
            sensitive_loc = any(
                str(part).lower() in SECRET_KEYS or "key" in str(part).lower() for part in loc
            )
        out = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if lowered in SECRET_KEYS or "key" in lowered or (sensitive_loc and lowered == "input"):
                out[key] = "[redacted]"
            else:
                out[key] = redact(item)
        return out
    if isinstance(value, list):
        return [redact(item) for item in value[:30]]
    if isinstance(value, str) and len(value) > 400:
        return value[:400] + "…"
    return value


def repair_prompt(*, title: str, message: str, where: str, request_id: str, trace: str, context: dict[str, Any]) -> str:
    ctx = redact(context)
    ctx_text = json.dumps(ctx, ensure_ascii=False, indent=2, default=str)
    return f"""אתה מהנדס תוכנה שמתקן את אפליקציית אוטוסקופ (Autoscope).
זו אפליקציית בדיקת רכב לפי לוחית: backend FastAPI ב-backend/app, frontend React+Vite ב-frontend/src.
אל תמציא קבצים שלא קיימים. תן תיקון מדויק או הנחיות הפעלה (Python/Node, פורט 8787/5173).

## שגיאה לא צפויה שדווחה על ידי משתמש
- כותרת: {title}
- הודעה: {message}
- איפה: {where}
- מזהה דיווח: {request_id}
- גרסת אפליקציה: {APP_VERSION}

## הקשר (מפתחות API הוסתרו)
{ctx_text}

## מחסנית (traceback)
```
{trace[:6000]}
```

## מה להחזיר
1. מה כנראה נשבר (משפט אחד).
2. איך המשתמש יכול להמשיך עכשיו (רענון, לבדוק שה-API רץ, לוחית תקינה).
3. תיקון קוד קונקרטי לקבצים הרלוונטיים, או פקודות בדיקה אם זו תשתית.
4. האם כדאי למפתח (mkdahan@gmail.com) לבדוק מפתח API / data.gov.il / NHTSA.
"""


def error_payload(
    *,
    title: str,
    message: str,
    where: str,
    exc: BaseException | None = None,
    context: dict[str, Any] | None = None,
    status_code: int = 500,
) -> dict[str, Any]:
    request_id = uuid.uuid4().hex[:12]
    trace = "".join(traceback.format_exception(exc)) if exc else ""
    ctx = redact(context or {})
    return {
        "error": True,
        "title": title,
        "message": message,
        "where": where,
        "request_id": request_id,
        "status_code": status_code,
        "developer_email": DEVELOPER_EMAIL,
        "repair_prompt": repair_prompt(
            title=title,
            message=message,
            where=where,
            request_id=request_id,
            trace=trace or message,
            context=ctx,
        ),
        "trace": (trace[-2500:] if trace else None),
        "context": ctx,
        "version": APP_VERSION,
    }


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, HTTPException):
        detail = exc.detail
        if isinstance(detail, dict) and detail.get("error"):
            return JSONResponse(status_code=exc.status_code, content=detail)
        payload = error_payload(
            title="הפעולה נכשלה",
            message=str(detail),
            where=str(request.url.path),
            context={"http_status": exc.status_code},
            status_code=exc.status_code,
        )
        return JSONResponse(status_code=exc.status_code, content=payload)
    payload = error_payload(
        title="שגיאה לא צפויה בשרת",
        message=str(exc) or exc.__class__.__name__,
        where=str(request.url.path),
        exc=exc,
        context={"method": request.method, "path": request.url.path},
        status_code=500,
    )
    return JSONResponse(status_code=500, content=payload)
