from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

import httpx

from ..config import HTTP_TIMEOUT, NHTSA_API, NHTSA_VPIC, USER_AGENT
from ..models import DatasetHit


def _make(vehicle: dict[str, Any] | None) -> tuple[str, str, str]:
    if not vehicle:
        return "", "", ""
    make = str(
        vehicle.get("Make")
        or vehicle.get("tozeret_nm")
        or ""
    )
    model = str(vehicle.get("Model") or vehicle.get("kinuy_mishari") or "")
    year = str(vehicle.get("ModelYear") or vehicle.get("shnat_yitzur") or "")
    make = make.replace("ארהב\"", "").replace("ארהב", "").strip()
    for prefix in ("שברולט", "Chevrolet"):
        if prefix.lower() in make.lower():
            make = "chevrolet"
    mapping = {
        "TRAVERSE": "traverse",
        "טראוורס": "traverse",
    }
    model = mapping.get(model.upper(), model)
    return make, model, year


async def _get_json(client: httpx.AsyncClient, url: str) -> dict[str, Any]:
    try:
        r = await client.get(
            url,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            timeout=HTTP_TIMEOUT,
        )
        r.raise_for_status()
        return r.json()
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


async def lookup_usa(
    client: httpx.AsyncClient,
    vin: str | None,
    vehicle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    datasets: list[DatasetHit] = []
    decoded = None
    if vin and len(vin) >= 11:
        payload = await _get_json(
            client, f"{NHTSA_VPIC}/DecodeVinValues/{quote(vin)}?format=json"
        )
        results = payload.get("Results") or []
        decoded = results[0] if results else None
        datasets.append(
            DatasetHit(
                dataset="nhtsa_vpic",
                label="NHTSA VIN decode (ארה״ב)",
                records=[decoded] if decoded else [],
                error=payload.get("error"),
            )
        )
        if decoded and not vehicle:
            vehicle = decoded

    make, model, year = _make(decoded or vehicle)
    extras: list[tuple[str, str, str]] = []
    if make and model and year.isdigit():
        extras = [
            (
                "nhtsa_recalls",
                "קריאות תיקון NHTSA לדגם",
                f"{NHTSA_API}/recalls/recallsByVehicle?make={quote(make)}&model={quote(model)}&modelYear={quote(year)}",
            ),
            (
                "nhtsa_complaints",
                "תלונות בטיחות NHTSA לדגם",
                f"{NHTSA_API}/complaints/complaintsByVehicle?make={quote(make)}&model={quote(model)}&modelYear={quote(year)}",
            ),
        ]
    payloads = await asyncio.gather(*[_get_json(client, url) for _, _, url in extras]) if extras else []
    for (key, label, _), payload in zip(extras, payloads, strict=False):
        results = payload.get("results") or payload.get("Results") or []
        if isinstance(results, dict):
            results = [results]
        datasets.append(
            DatasetHit(
                dataset=key,
                label=label,
                records=results[:40] if isinstance(results, list) else [],
                error=payload.get("error") if not results else None,
            )
        )

    return {"vehicle": decoded, "datasets": datasets}
