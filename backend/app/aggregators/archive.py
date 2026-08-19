from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

import httpx

from ..config import USER_AGENT, WAYBACK_CDX
from ..models import DatasetHit, SourceLink
from ..normalize import format_il_plate

CDX_TIMEOUT = 8.0


def listing_archive_links(plate: str) -> list[SourceLink]:
    dashed = format_il_plate(plate)
    digits = "".join(ch for ch in plate if ch.isdigit())
    q_he = quote(f'"{dashed}" OR "{digits}"')
    return [
        SourceLink(
            id="carzone_ads",
            name="Carzone — מודעות עבר לפי לוחית",
            category="listing-history",
            url=f"https://www.carzone.co.il/car-report/{dashed}/",
            notes="המאגר המסחרי העיקרי: מודעות קודמות + תמונות. לא API ציבורי.",
            status="paid",
        ),
        SourceLink(
            id="autoboom_history",
            name="Autoboom — היסטוריית מכירות",
            category="listing-history",
            url="https://autoboom.co.il/check-car",
            notes="מתי פורסם, ק״מ במודעה, כמה זמן היה בשוק — כשזמין.",
            status="deeplink",
        ),
        SourceLink(
            id="google_yad2_plate",
            name="גוגל — מודעות יד2 עם הלוחית",
            category="listing-history",
            url=f"https://www.google.com/search?q={q_he}+site%3Ayad2.co.il",
            notes="יד2 מוחקת מודעות שנסגרו. גוגל לפעמים שומר שרידים אם הלוחית הופיעה בטקסט.",
            status="deeplink",
        ),
        SourceLink(
            id="google_wayback_plate",
            name="גוגל על ארכיון האינטרנט",
            category="listing-history",
            url=f"https://www.google.com/search?q={q_he}+site%3Aweb.archive.org+(yad2+OR+carzone+OR+meshumeshet)",
            status="deeplink",
        ),
        SourceLink(
            id="archive_today",
            name="archive.today",
            category="listing-history",
            url=f"https://archive.ph/?q={quote(dashed)}",
            notes="ארכיון ידני. כיסוי ליד2 נמוך כי הדפים דינמיים.",
            status="deeplink",
        ),
        SourceLink(
            id="wayback_carzone",
            name="Wayback — דוח Carzone ללוחית",
            category="listing-history",
            url=f"https://web.archive.org/web/*/{quote('https://www.carzone.co.il/car-report/' + dashed + '/', safe='')}",
            status="deeplink",
        ),
    ]


async def _cdx(client: httpx.AsyncClient, url: str) -> list[dict[str, Any]]:
    api = (
        f"{WAYBACK_CDX}?url={quote(url, safe='')}&output=json&limit=8"
        "&fl=timestamp,original,statuscode&filter=statuscode:200&collapse=digest"
    )
    try:
        r = await client.get(
            api,
            headers={"User-Agent": USER_AGENT},
            timeout=CDX_TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        if not isinstance(data, list) or len(data) < 2:
            return []
        headers = data[0]
        rows = []
        for item in data[1:]:
            rec = dict(zip(headers, item, strict=False))
            ts = rec.get("timestamp") or ""
            original = rec.get("original") or url
            rec["wayback_url"] = f"https://web.archive.org/web/{ts}/{original}" if ts else original
            rec["queried"] = url
            rows.append(rec)
        return rows
    except Exception:
        return []


async def lookup_listing_archives(client: httpx.AsyncClient, plate: str) -> DatasetHit:
    dashed = format_il_plate(plate)
    targets = [
        f"https://www.carzone.co.il/car-report/{dashed}/",
        f"https://www.carzone.co.il/car-report/{dashed}",
    ]
    chunks = await asyncio.gather(*[_cdx(client, u) for u in targets])
    rows: list[dict[str, Any]] = []
    for chunk in chunks:
        rows.extend(chunk)
    return DatasetHit(
        dataset="listing_archives",
        label="ארכיון מודעות (Wayback לפי כתובות שמכילות לוחית)",
        records=rows,
        error=None
        if rows
        else "אין צילומי Wayback לכתובות עם הלוחית. יד2 לא שומרת לוחית ב-URL, לכן ארכיון כללי לא מוצא לפי מספר רכב.",
    )
