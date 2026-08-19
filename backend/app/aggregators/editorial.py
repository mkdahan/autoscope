from __future__ import annotations

import html as html_lib
import re
from typing import Any
from urllib.parse import quote

import httpx

from ..knowledge.slugs import make_slug, model_slug, search_phrase
from ..models import MagazineCard, SourceLink

AUTO_TIMEOUT = 8.0


def _year(vehicle: dict[str, Any] | None) -> str:
    y = (vehicle or {}).get("shnat_yitzur") or (vehicle or {}).get("ModelYear")
    if isinstance(y, (int, float)):
        return str(int(y))
    return str(y or "").strip()


def auto_urls(vehicle: dict[str, Any] | None) -> tuple[str | None, str | None, str]:
    make = make_slug(vehicle)
    model = model_slug(vehicle)
    year = _year(vehicle)
    phrase = search_phrase(vehicle, year)
    search = f"https://www.auto.co.il/searchresults/?q={quote(phrase)}"
    if not make:
        return None, None, search
    catalog = f"https://www.auto.co.il/cars/{make}/"
    if model:
        catalog = f"https://www.auto.co.il/cars/{make}/{model}/"
    year_url = f"{catalog}{year}/" if model and year else None
    return catalog, year_url, search


def forum_search_url(vehicle: dict[str, Any] | None) -> str:
    year = _year(vehicle)
    q = search_phrase(vehicle, year)
    return (
        "https://carsforum.co.il/search/?q="
        + quote(q)
        + "&quick=1&type=forums_topic&sortby=relevancy"
    )


def _extract_meta(page: str, attr: str) -> str:
    pat = rf'(?:property|name)="{attr}"\s+content="([^"]+)"'
    m = re.search(pat, page, re.I)
    if not m:
        m = re.search(rf'content="([^"]+)"\s+(?:property|name)="{attr}"', page, re.I)
    if not m:
        return ""
    return html_lib.unescape(m.group(1)).strip()


def _issues(page: str) -> list[str]:
    text = re.sub(r"<script[\s\S]*?</script>", " ", page, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = html_lib.unescape(text)
    issues: list[str] = []
    for label in ("תקלות נפוצות", "תקלות ידועות", "חסרונות", "נקודות חולשה"):
        idx = text.find(label)
        if idx < 0:
            continue
        chunk = re.sub(r"\s+", " ", text[idx : idx + 700]).strip()
        if chunk and chunk not in issues:
            issues.append(chunk[:420])
    return issues[:3]


async def fetch_auto_magazine(client: httpx.AsyncClient, vehicle: dict[str, Any] | None) -> MagazineCard | None:
    catalog, year_url, search = auto_urls(vehicle)
    tried = [u for u in (year_url, catalog) if u]
    last_url = search
    summary = ""
    title = "מגזין אוטו — חוות דעת לדגם"
    issues: list[str] = []
    fetched = False
    for url in tried:
        try:
            r = await client.get(url, timeout=AUTO_TIMEOUT, follow_redirects=True)
            if r.status_code >= 400 or "text/html" not in (r.headers.get("content-type") or ""):
                continue
            page = r.text[:180_000]
            title = _extract_meta(page, "og:title") or title
            summary = _extract_meta(page, "og:description") or summary
            issues = _issues(page) or issues
            if summary or issues:
                fetched = True
                last_url = str(r.url)
                break
        except Exception:
            continue
    if not catalog and not fetched:
        return MagazineCard(title=title, url=search, year_url=year_url, fetched=False)
    return MagazineCard(
        title=title[:180],
        summary=summary[:700],
        known_issues=issues,
        url=last_url if fetched else (year_url or catalog or search),
        year_url=year_url,
        fetched=fetched,
    )


def editorial_links(vehicle: dict[str, Any] | None) -> list[SourceLink]:
    catalog, year_url, search = auto_urls(vehicle)
    forum = forum_search_url(vehicle)
    tapuz = "https://www.tapuz.co.il/search?q=" + quote(search_phrase(vehicle, _year(vehicle)))
    links = [
        SourceLink(
            id="auto_magazine",
            name="מגזין אוטו — חוות דעת לדגם" + (f" {_year(vehicle)}" if _year(vehicle) else ""),
            category="editorial",
            url=year_url or catalog or search,
            notes="עמוד הדגם לפי יצרן/דגם/שנה. חוות דעת ותקלות נפוצות כפי שפורסמו באוטו — בלי גרידת מאמרים בתשלום.",
            status="deeplink" if not year_url else "live",
        ),
        SourceLink(
            id="carsforum",
            name="קארספורום — חיפוש מוכן לדגם",
            category="forum",
            url=forum,
            notes="הפורום הפעיל ביותר לרכב בישראל. החיפוש ממולא לפי יצרן, דגם ושנה.",
            status="deeplink",
        ),
        SourceLink(
            id="tapuz_cars",
            name="תפוז — פורום מכוניות",
            category="forum",
            url=tapuz,
            notes="פורום ותיק; חיפוש משלים לקארספורום.",
            status="deeplink",
        ),
    ]
    if catalog and year_url:
        links.insert(
            1,
            SourceLink(
                id="auto_catalog",
                name="אוטו — קטלוג הדגם (כל השנים)",
                category="editorial",
                url=catalog,
                status="deeplink",
            ),
        )
    return links
