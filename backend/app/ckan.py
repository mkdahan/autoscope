from __future__ import annotations

import json
from typing import Any

import httpx

from .config import CKAN_URL, HTTP_TIMEOUT, USER_AGENT


async def datastore_search(
    client: httpx.AsyncClient,
    resource_id: str,
    filters: dict[str, Any] | None = None,
    *,
    limit: int = 20,
    q: str | None = None,
    offset: int = 0,
) -> dict[str, Any]:
    params: dict[str, Any] = {"resource_id": resource_id, "limit": limit}
    if offset:
        params["offset"] = offset
    if filters:
        params["filters"] = json.dumps(filters, ensure_ascii=False)
    if q:
        params["q"] = q
    try:
        response = await client.get(
            CKAN_URL,
            params=params,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=HTTP_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("success"):
            return {
                "success": False,
                "error": str(payload.get("error") or "CKAN unsuccessful"),
                "result": {"records": [], "total": 0},
            }
        return payload
    except Exception as exc:  # noqa: BLE001 — surface upstream as dataset error
        return {
            "success": False,
            "error": str(exc),
            "result": {"records": [], "total": 0},
        }


def records_of(payload: dict[str, Any]) -> list[dict[str, Any]]:
    if not payload.get("success"):
        return []
    result = payload.get("result") or {}
    return list(result.get("records") or [])


def total_of(payload: dict[str, Any]) -> int | None:
    if not payload.get("success"):
        return None
    return (payload.get("result") or {}).get("total")
