from __future__ import annotations

import asyncio
from typing import Any

import httpx

from ..ckan import datastore_search, records_of, total_of
from ..config import IL_RESOURCES
from ..models import DatasetHit
from .editorial import auto_urls


REGISTRY_ORDER = [
    ("active_private", "רישום פעיל — פרטי/מסחרי"),
    ("public_vehicles", "רכב ציבורי (מוניות / אוטובוסים / הסעות)"),
    ("personal_import", "יבוא אישי"),
    ("inactive_with_model", "לא פעיל — עם קוד דגם"),
    ("inactive_without_model", "לא פעיל — ללא קוד דגם"),
    ("final_cancel", "ביטול רישוי סופי"),
]

PLATE_FIELD = {
    "hagbalat_recall": "MISPAR_RECHEV",
    "disabled_parking": "MISPAR RECHEV",
}


def classify_ownership(rows: list[dict[str, Any]]) -> dict[str, Any]:
    timeline = [
        {"from": row.get("baalut_dt"), "type": row.get("baalut")}
        for row in rows
    ]
    types = [str(row.get("baalut") or "") for row in rows]
    blob = " ".join(types)
    return {
        "timeline": timeline,
        "types": types,
        "had_lease": any(x in blob for x in ("החכר", "ליסינג")),
        "had_rental": "השכרה" in blob,
        "had_dealer": "סוחר" in blob,
        "had_company": "חברה" in blob,
    }


async def _search_plate(
    client: httpx.AsyncClient,
    resource_id: str,
    plate: int,
    limit: int = 20,
    field: str = "mispar_rechev",
) -> dict[str, Any]:
    return await datastore_search(client, resource_id, {field: plate}, limit=limit)


async def lookup_israel(client: httpx.AsyncClient, plate: int) -> dict[str, Any]:
    registry_tasks = {
        key: asyncio.create_task(_search_plate(client, IL_RESOURCES[key], plate, 5))
        for key, _ in REGISTRY_ORDER
        if key in IL_RESOURCES
    }
    extra_tasks = {
        "hagbalat_recall": asyncio.create_task(
            _search_plate(
                client,
                IL_RESOURCES["hagbalat_recall"],
                plate,
                50,
                PLATE_FIELD["hagbalat_recall"],
            )
        ),
        "disabled_parking": asyncio.create_task(
            _search_plate(
                client,
                IL_RESOURCES["disabled_parking"],
                plate,
                5,
                PLATE_FIELD["disabled_parking"],
            )
        ),
        "mileage": asyncio.create_task(
            _search_plate(client, IL_RESOURCES["mileage"], plate, 20)
        ),
        "ownership": asyncio.create_task(
            _search_plate(client, IL_RESOURCES["ownership"], plate, 50)
        ),
    }

    registry_payloads = {k: await t for k, t in registry_tasks.items()}
    extras = {k: await t for k, t in extra_tasks.items()}

    vehicle = None
    source = None
    datasets: list[DatasetHit] = []

    for key, label in REGISTRY_ORDER:
        payload = registry_payloads.get(key) or {}
        recs = records_of(payload)
        datasets.append(
            DatasetHit(
                dataset=key,
                label=label,
                records=recs,
                error=None if payload.get("success") else payload.get("error"),
            )
        )
        if vehicle is None and recs:
            vehicle = recs[0]
            source = key

    for key, label in (
        ("hagbalat_recall", "קריאות תיקון פתוחות לפי לוחית"),
        ("disabled_parking", "תג חניה לנכה"),
        ("mileage", "קילומטראז׳ / שינוי מבנה"),
        ("ownership", "היסטוריית בעלות"),
    ):
        payload = extras[key]
        datasets.append(
            DatasetHit(
                dataset=key,
                label=label,
                records=records_of(payload),
                error=None if payload.get("success") else payload.get("error"),
            )
        )

    wltp_records: list[dict[str, Any]] = []
    model_count = None
    model_year_count = None
    public_model_count = None
    recall_catalog: list[dict[str, Any]] = []

    if vehicle:
        tozeret_cd = vehicle.get("tozeret_cd")
        degem_cd = vehicle.get("degem_cd")
        shnat = vehicle.get("shnat_yitzur")
        sug = vehicle.get("sug_degem")
        if isinstance(tozeret_cd, (int, float)) and isinstance(degem_cd, (int, float)):
            filters: dict[str, Any] = {
                "tozeret_cd": int(tozeret_cd),
                "degem_cd": int(degem_cd),
            }
            if isinstance(sug, str) and sug:
                filters["sug_degem"] = sug
            wltp_payload = await datastore_search(
                client, IL_RESOURCES["wltp"], filters, limit=10
            )
            wltp_records = records_of(wltp_payload)
            datasets.append(
                DatasetHit(
                    dataset="wltp",
                    label="מפרט WLTP / צריכה",
                    records=wltp_records,
                    error=None if wltp_payload.get("success") else wltp_payload.get("error"),
                )
            )
            count_payload = await datastore_search(
                client,
                IL_RESOURCES["active_private"],
                {"tozeret_cd": int(tozeret_cd), "degem_cd": int(degem_cd)},
                limit=0,
            )
            model_count = total_of(count_payload)
            public_count_payload = await datastore_search(
                client,
                IL_RESOURCES["public_vehicles"],
                {"tozeret_cd": int(tozeret_cd), "degem_cd": int(degem_cd)},
                limit=0,
            )
            public_model_count = total_of(public_count_payload)
            if isinstance(shnat, (int, float)):
                year_payload = await datastore_search(
                    client,
                    IL_RESOURCES["active_private"],
                    {
                        "tozeret_cd": int(tozeret_cd),
                        "degem_cd": int(degem_cd),
                        "shnat_yitzur": int(shnat),
                    },
                    limit=0,
                )
                model_year_count = total_of(year_payload)
                price_filters = {
                    "tozeret_cd": int(tozeret_cd),
                    "degem_cd": int(degem_cd),
                    "shnat_yitzur": int(shnat),
                }
                price_payload = await datastore_search(
                    client, IL_RESOURCES["importer_prices"], price_filters, limit=10
                )
                datasets.append(
                    DatasetHit(
                        dataset="importer_prices",
                        label="מחירון יבואן רשמי (רכב חדש בזמן הייבוא)",
                        records=records_of(price_payload),
                        error=None if price_payload.get("success") else price_payload.get("error"),
                    )
                )
            else:
                price_payload = await datastore_search(
                    client,
                    IL_RESOURCES["importer_prices"],
                    {"tozeret_cd": int(tozeret_cd), "degem_cd": int(degem_cd)},
                    limit=10,
                )
                datasets.append(
                    DatasetHit(
                        dataset="importer_prices",
                        label="מחירון יבואן רשמי (רכב חדש בזמן הייבוא)",
                        records=records_of(price_payload),
                        error=None if price_payload.get("success") else price_payload.get("error"),
                    )
                )

        recall_ids = []
        for row in records_of(extras["hagbalat_recall"]):
            rid = row.get("RECALL_ID") or row.get("recall_id")
            if rid is not None:
                recall_ids.append(rid)
        catalog_hits = await asyncio.gather(
            *[
                datastore_search(
                    client, IL_RESOURCES["recall_catalog"], {"RECALL_ID": rid}, limit=5
                )
                for rid in recall_ids[:12]
            ]
        ) if recall_ids else []
        for payload in catalog_hits:
            recall_catalog.extend(records_of(payload))
        if recall_catalog:
            datasets.append(
                DatasetHit(
                    dataset="recall_catalog",
                    label="קטלוג קריאות תיקון",
                    records=recall_catalog,
                )
            )

    public_hit = bool(records_of(registry_payloads.get("public_vehicles") or {}))
    public_kind = None
    if public_hit:
        public_kind = (records_of(registry_payloads.get("public_vehicles") or {})[0] or {}).get(
            "sug_rechev_nm"
        )
    ownership_summary = classify_ownership(records_of(extras["ownership"]))
    similar: list[dict[str, Any]] = []
    if vehicle:
        sug = vehicle.get("sug_degem")
        shnat = vehicle.get("shnat_yitzur")
        current_model = vehicle.get("kinuy_mishari")
        if isinstance(sug, str) and sug and isinstance(shnat, (int, float)):
            sim_payload = await datastore_search(
                client,
                IL_RESOURCES["active_private"],
                {"sug_degem": sug, "shnat_yitzur": int(shnat)},
                limit=50,
            )
            seen: set[tuple[str, str]] = set()
            for rec in records_of(sim_payload):
                make = str(rec.get("tozeret_nm") or "")
                model = str(rec.get("kinuy_mishari") or "")
                if not model or model == current_model:
                    continue
                key = (make, model)
                if key in seen:
                    continue
                seen.add(key)
                fake = {"tozeret_nm": make, "kinuy_mishari": model, "shnat_yitzur": int(shnat)}
                catalog, year_url, search = auto_urls(fake)
                similar.append(
                    {
                        "make": make,
                        "model": model,
                        "year": int(shnat),
                        "fuel": rec.get("sug_delek_nm"),
                        "color": rec.get("tzeva_rechev"),
                        "category": sug,
                        "magazine_url": year_url or catalog or search,
                    }
                )
                if len(similar) >= 6:
                    break
    return {
        "vehicle": vehicle,
        "registry_source": source,
        "datasets": datasets,
        "model_count": model_count,
        "model_year_count": model_year_count,
        "public_model_count": public_model_count,
        "is_public_fleet": public_hit,
        "public_kind": public_kind,
        "ownership_summary": ownership_summary,
        "wltp": wltp_records,
        "similar": similar,
    }
