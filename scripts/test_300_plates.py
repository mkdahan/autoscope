"""Sample ~300 Israeli plates from data.gov.il and verify registry lookup."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx

from app.ckan import datastore_search, records_of
from app.config import HTTP_TIMEOUT, IL_RESOURCES, USER_AGENT
from app.models import LookupRequest
from app.orchestrator import run_lookup

OUT = Path(__file__).resolve().parents[1] / "_plate_test.json"
N = 300


async def sample_plates(client: httpx.AsyncClient) -> list[int]:
    plates: list[int] = []
    for offset in (0, 100, 200, 400, 800, 1200):
        payload = await datastore_search(
            client,
            IL_RESOURCES["active_private"],
            limit=100,
            offset=offset,
        )
        for rec in records_of(payload):
            raw = rec.get("mispar_rechev")
            try:
                plates.append(int(raw))
            except (TypeError, ValueError):
                continue
        if len(plates) >= N:
            break
    # unique preserve order
    seen: set[int] = set()
    uniq: list[int] = []
    for p in plates:
        if p in seen:
            continue
        seen.add(p)
        uniq.append(p)
        if len(uniq) >= N:
            break
    return uniq


async def check_one(client: httpx.AsyncClient, plate: int, sem: asyncio.Semaphore) -> dict:
    async with sem:
        payload = await datastore_search(
            client,
            IL_RESOURCES["active_private"],
            {"mispar_rechev": plate},
            limit=1,
        )
        recs = records_of(payload)
        ok = bool(recs)
        rec = recs[0] if recs else {}
        return {
            "plate": plate,
            "ok": ok,
            "error": None if payload.get("success") else payload.get("error"),
            "make": rec.get("tozeret_nm"),
            "model": rec.get("kinuy_mishari"),
            "year": rec.get("shnat_yitzur"),
        }


async def main() -> None:
    sem = asyncio.Semaphore(16)
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}) as client:
        plates = await sample_plates(client)
        results = await asyncio.gather(*[check_one(client, p, sem) for p in plates])
    ok = sum(1 for r in results if r["ok"])
    full_ok = []
    # a handful of full-stack lookups including the known Traverse
    for q in ["251-45-901", str(plates[0]), str(plates[len(plates) // 2])]:
        try:
            report = await run_lookup(LookupRequest(query=q, country="IL", language="he"))
            full_ok.append(
                {
                    "query": q,
                    "ok": bool(report.vehicle),
                    "headline": (report.buyer_summary.headline if report.buyer_summary else None),
                    "magazine": bool(report.buyer_summary and report.buyer_summary.magazine),
                    "image": bool(report.image),
                    "similar": len(report.similar_cars),
                    "fields": len(report.buyer_fields),
                }
            )
        except Exception as exc:  # noqa: BLE001
            full_ok.append({"query": q, "ok": False, "error": str(exc)})
    payload = {
        "sampled": len(results),
        "registry_hits": ok,
        "registry_rate": round(ok / max(len(results), 1), 4),
        "failures": [r for r in results if not r["ok"]][:20],
        "full_lookups": full_ok,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if ok < int(0.9 * len(results)) or not all(x.get("ok") for x in full_ok):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
