from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

from ..knowledge.slugs import color_en, english_names
from ..models import VehicleImage

WIKI_TIMEOUT = 7.0


async def _wiki_thumb(client: httpx.AsyncClient, title: str) -> tuple[str, str] | None:
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
    try:
        r = await client.get(url, timeout=WIKI_TIMEOUT, follow_redirects=True)
        if r.status_code >= 400:
            return None
        data = r.json()
        thumb = (data.get("thumbnail") or {}).get("source")
        if not thumb:
            return None
        credit = str(data.get("title") or title)
        return thumb, credit
    except Exception:
        return None


async def _search_thumb(client: httpx.AsyncClient, query: str) -> tuple[str, str] | None:
    try:
        r = await client.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": 1,
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 640,
                "format": "json",
            },
            timeout=WIKI_TIMEOUT,
        )
        if r.status_code >= 400:
            return None
        pages = ((r.json().get("query") or {}).get("pages") or {})
        for page in pages.values():
            src = ((page.get("thumbnail") or {}).get("source"))
            if src:
                return src, str(page.get("title") or query)
    except Exception:
        return None
    return None


async def fetch_vehicle_image(client: httpx.AsyncClient, vehicle: dict[str, Any] | None) -> VehicleImage | None:
    if not vehicle:
        return None
    make, model = english_names(vehicle)
    if not make or not model:
        return None
    year = vehicle.get("shnat_yitzur") or vehicle.get("ModelYear")
    year_s = str(int(year)) if isinstance(year, (int, float)) else str(year or "")
    color = color_en(vehicle)
    queries: list[tuple[str, bool]] = []
    if color and year_s:
        queries.append((f"{year_s} {make} {model} {color}", True))
    if year_s:
        queries.append((f"{year_s} {make} {model}", False))
    queries.append((f"{make} {model}", False))
    title = f"{make}_{model}".replace(" ", "_")
    hit = await _wiki_thumb(client, title)
    if hit:
        url, credit = hit
        return VehicleImage(url=url, source="wikipedia", credit=credit, matched_color=False)
    for q, color_match in queries:
        hit = await _search_thumb(client, q)
        if hit:
            url, credit = hit
            return VehicleImage(url=url, source="wikipedia", credit=credit, matched_color=color_match)
    return None
