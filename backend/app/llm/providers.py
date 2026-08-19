from __future__ import annotations

from typing import Any

import httpx

from ..config import HTTP_TIMEOUT, LLM_PROVIDERS, USER_AGENT


class LlmError(RuntimeError):
    pass


async def chat_completion(
    *,
    provider: str,
    api_key: str,
    model: str | None,
    messages: list[dict[str, str]],
    base_url: str | None = None,
) -> str:
    spec = LLM_PROVIDERS.get(provider)
    if not spec:
        raise LlmError(f"ספק לא נתמך: {provider}")
    model_name = model or spec["default_model"]
    root = (base_url or spec["base_url"]).rstrip("/")
    timeout = httpx.Timeout(90.0, connect=20.0)

    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": USER_AGENT}) as client:
        if spec["auth"] == "anthropic":
            if not api_key:
                raise LlmError("חסר API key ל-Anthropic")
            r = await client.post(
                f"{root}{spec['chat_path']}",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": model_name,
                    "max_tokens": 4000,
                    "messages": [m for m in messages if m.get("role") != "system"],
                    "system": next((m["content"] for m in messages if m.get("role") == "system"), ""),
                },
            )
            _raise(r)
            data = r.json()
            return "".join(b.get("text", "") for b in data.get("content") or [])

        if spec["auth"] == "google":
            if not api_key:
                raise LlmError("חסר API key ל-Google")
            url = f"{root}/models/{model_name}:generateContent"
            contents = []
            system = ""
            for m in messages:
                if m.get("role") == "system":
                    system += m.get("content") or ""
                    continue
                role = "user" if m.get("role") == "user" else "model"
                contents.append({"role": role, "parts": [{"text": m.get("content") or ""}]})
            r = await client.post(
                url,
                params={"key": api_key},
                json={
                    "systemInstruction": {"parts": [{"text": system}]} if system else None,
                    "contents": contents,
                },
            )
            _raise(r)
            data = r.json()
            cands = data.get("candidates") or []
            parts = ((cands[0].get("content") or {}).get("parts") or []) if cands else []
            return "".join(p.get("text", "") for p in parts)

        headers = {"content-type": "application/json"}
        if spec["auth"] == "bearer":
            if not api_key:
                raise LlmError(f"חסר API key ל-{spec['label']}")
            headers["Authorization"] = f"Bearer {api_key}"
        r = await client.post(
            f"{root}{spec['chat_path']}",
            headers=headers,
            json={"model": model_name, "messages": messages, "temperature": 0.4},
        )
        _raise(r)
        data = r.json()
        return (
            ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
            or ""
        )


def _raise(response: httpx.Response) -> None:
    if response.status_code >= 400:
        detail: Any
        try:
            detail = response.json()
        except Exception:
            detail = response.text[:500]
        raise LlmError(f"LLM {response.status_code}: {detail}")
