from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import asyncio

import httpx

from .aggregators.archive import listing_archive_links, lookup_listing_archives
from .aggregators.china import lookup_china
from .aggregators.editorial import editorial_links, fetch_auto_magazine, forum_search_url
from .aggregators.europe import lookup_europe
from .aggregators.israel import lookup_israel
from .aggregators.marketplaces import eu_links, il_marketplace_links, us_links
from .aggregators.media import fetch_vehicle_image
from .aggregators.usa import lookup_usa
from .config import APP_VERSION, HTTP_TIMEOUT, USER_AGENT
from .knowledge.buyer import build_buyer_fields, build_buyer_summary
from .knowledge.market import estimate_market
from .llm.prompt import build_prompt
from .models import DatasetHit, LookupRequest, SimilarCar, SourceLink, VehicleImage, VehicleReport
from .normalize import detect_query, format_il_plate


def _flag(level: str, title: str, detail: str, action: str | None = None) -> dict[str, str]:
    text = detail
    act = action
    if act is None and " — " in text:
        text, act = text.rsplit(" — ", 1)
    row: dict[str, str] = {"level": level, "title": title, "detail": text}
    if act:
        row["action"] = act.strip()
    return row


def _flags_il(vehicle: dict[str, Any] | None, extra: dict[str, Any], datasets: list[DatasetHit]) -> list[dict[str, str]]:
    flags: list[dict[str, str]] = []
    if not vehicle:
        flags.append(
            _flag(
                "warn",
                "לא נמצא ברישום הפעיל",
                "ייתכן שהרכב לא פעיל, בוטל, או שהלוחית שגויה.",
                "אל תשלמו מקדמה לפני בדיקת רישיון פיזי.",
            )
        )
        return flags
    zihum = vehicle.get("kvutzat_zihum")
    if isinstance(zihum, (int, float)) and zihum >= 13:
        flags.append(
            _flag(
                "warn",
                "קבוצת זיהום גבוהה",
                f"קבוצה {int(zihum)}/15 — אגרה, דלק וערך מכירה נפגעים.",
            )
        )
    baalut = str(vehicle.get("baalut") or "")
    summary = extra.get("ownership_summary") or {}
    if summary.get("had_lease") or any(x in baalut for x in ("ליסינג", "החכר")):
        flags.append(
            _flag(
                "warn",
                "היה בליסינג / החכר",
                "מופיע בהיסטוריית הבעלות כהחכר. אין שם חברה (אלבר/שלמה וכו') במאגר הפתוח.",
                "דרשו דוח טיפולים ודוח נזקים מהמוכר/חברת הליסינג.",
            )
        )
    if summary.get("had_rental") or "השכרה" in baalut:
        flags.append(
            _flag(
                "alert",
                "היה רכב השכרה",
                "מקוריות «השכרה» נשארת ברישיון לתמיד גם אחרי מכירה לפרטי. בלאי נהגים מרובים.",
                "דרשו דוח נזקים והיסטוריית טיפולים בכתב — לא בעל-פה.",
            )
        )
    if summary.get("had_dealer"):
        flags.append(
            _flag(
                "info",
                "עבר אצל סוחר",
                "יש תקופת בעלות «סוחר» — שאלו כמה זמן עמד במגרש ומדוע.",
            )
        )
    tozeret = str(vehicle.get("tozeret_nm") or "")
    if "ארהב" in tozeret or "ארה״ב" in tozeret:
        flags.append(
            _flag(
                "info",
                "מפרט אמריקאי / יבוא",
                "חלפים, תוכנות מוסך וביטוח שונים ממפרט אירופי מקומי.",
                "בדקו מוסך שמכיר את המפרט ופרמיית ביטוח לפני מקדמה.",
            )
        )
    importer = next((d for d in datasets if d.dataset == "importer_prices"), None)
    if importer is not None and not importer.records:
        flags.append(
            _flag(
                "info",
                "אין מחירון יבואן רשמי לדגם+שנה",
                "הדגם לא מופיע במחירון היבואנים הממשלתי — נפוץ ביבוא אישי/מקביל. אין מחיר חדש רשמי להשוות אליו.",
            )
        )
    if extra.get("is_public_fleet"):
        kind = extra.get("public_kind") or "מונית/הסעות/אוטובוס"
        flags.append(
            _flag(
                "alert",
                f"רכב ציבורי פעיל: {kind}",
                "הלוחית במאגר כלי הרכב הציבוריים. אם אתם קונים לשימוש פרטי — זו כנראה לא העסקה.",
            )
        )
    if extra.get("public_model_count"):
        flags.append(
            _flag(
                "info",
                "הדגם מופיע בצי ציבורי",
                f"{extra['public_model_count']} כלי רכב ציבוריים מאותו דגם (מוניות/הסעות) — בדקו בלאי הסעות גם אם הלוחית הזו פרטית.",
            )
        )
    recalls = next((d for d in datasets if d.dataset == "hagbalat_recall"), None)
    if recalls and recalls.records:
        flags.append(
            _flag(
                "alert",
                "קריאת תיקון פתוחה",
                f"{len(recalls.records)} רשומות לפי לוחית.",
                "ודאו שהקריאה טופלה במוסך מורשה לפני חתימה.",
            )
        )
    ownership = next((d for d in datasets if d.dataset == "ownership"), None)
    if ownership and len(ownership.records) >= 3:
        flags.append(
            _flag(
                "warn",
                "ריבוי העברות בעלות",
                f"{len(ownership.records)} רשומות במאגר הבעלות — שאלו למה הרכב עובר ידיים.",
            )
        )
    mileage = next((d for d in datasets if d.dataset == "mileage"), None)
    if mileage and mileage.records:
        for row in mileage.records:
            blob = " ".join(str(v) for v in row.values()).lower()
            if any(k in blob for k in ("פגום", "שלדה", "תאונה", "שינוי מבנה")):
                flags.append(
                    _flag(
                        "alert",
                        "שינוי מבנה / סימון חריג",
                        "יש רשומה במאגר שינוי מבנה — בדוק שמאות.",
                    )
                )
                break
    return flags


def _limitations(country: str) -> list[str]:
    common = [
        "אין מאגר תאונות ציבורי לפי לוחית רישוי בישראל (הלמ״ס/משטרה מפרסמים סטטיסטיקה מצרפית בלבד).",
        "מחירון לוי יצחק אי אפשר לשלוף: מוצר קנייני בלי API, האפליקציה רק בטלפון/מק Apple. אין VM של אנדרואיד אצלנו. חלופות: האפליקציה הרשמית + הדבקה ידנית, מחירון העם, יד2, מחירון יבואן אם קיים.",
        "יד2 / Carzone / משומשת / Carwiz בלי API פתוח; אוטוסקופ נותן קישור חיפוש ולא גורד מודעות.",
        "אין פרמיית ביטוח לפי לוחית במאגרי הממשלה. יש שיערוך לפי ממוצע ארצי (כנסת 2023) + מאפייני הרכב — לא הצעת מחיר. שעבוד: רשם המשכונות / העברת בעלות.",
        "אין מאגר ציים של אלבר/שלמה/הרץ לפי לוחית. יש רק סוג בעלות במשרד התחבורה: פרטי / החכר / השכרה / סוחר — בלי שם החברה.",
        "מונית לשעבר: המאגר הציבורי מכיל מוניות פעילות בלבד. אחרי המרה לפרטי הלוחית יוצאת משם; נשאר לחפש בהיסטוריית בעלות ובדוחות מסחריים.",
        "משכון: רשם המשכונות (לרוב לפי ת.ז. של המוכר, אגרה). עיקול/שעבוד במשרד הרישוי מתגלים בהעברת בעלות. אין מאגר כינוס אחוד לפי לוחית — מודעות בלוח כונס ביד2 / konesy2.",
        "יד2 לא מפרסמת ארכיון מודעות לפי לוחית. כתובת המודעה היא טוקן אטום. מי ששומר היסטוריה: Carzone ו-Autoboom (מסחרי), לא Wayback.",
    ]
    if country == "US":
        common.append("בארה״ב חיפוש לפי לוחית הוא ברמת מדינה ולא פדרלי. VIN הוא המפתח החינמי (NHTSA).")
    if country == "EU":
        common.append("ברוב מדינות אירופה אין API לוחית פתוח. בהולנד RDW הוא יוצא הדופן.")
    if country == "CN":
        common.append("בסין אין מאגר מפתחים ציבורי לפי לוחית.")
    return common


async def run_lookup(req: LookupRequest) -> VehicleReport:
    normalized, query_type, guessed = detect_query(req.query)
    country = guessed if req.country == "AUTO" else req.country
    if query_type == "vin" and req.country == "AUTO":
        country = "US"

    datasets: list[DatasetHit] = []
    sources: list[SourceLink] = []
    vehicle = None
    registry_source = None
    extra: dict[str, Any] = {"limitations": _limitations(country)}

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}) as client:
        if country == "IL" and query_type in {"plate", "unknown"}:
            il = await lookup_israel(client, int(normalized) if normalized.isdigit() else 0)
            vehicle = il["vehicle"]
            registry_source = il["registry_source"]
            datasets.extend(il["datasets"])
            extra["model_count"] = il.get("model_count")
            extra["model_year_count"] = il.get("model_year_count")
            extra["public_model_count"] = il.get("public_model_count")
            extra["is_public_fleet"] = il.get("is_public_fleet")
            extra["public_kind"] = il.get("public_kind")
            extra["ownership_summary"] = il.get("ownership_summary") or {}
            extra["similar"] = il.get("similar") or []
            sources.extend(il_marketplace_links(normalized, vehicle))
            sources.extend(listing_archive_links(normalized))
            datasets.append(await lookup_listing_archives(client, normalized))
            vin = (vehicle or {}).get("misgeret")
            if vin:
                usa = await lookup_usa(client, str(vin), vehicle)
                datasets.extend(usa["datasets"])

        elif country == "US":
            vin = normalized if query_type == "vin" else None
            usa = await lookup_usa(client, vin)
            vehicle = usa.get("vehicle")
            registry_source = "nhtsa_vpic"
            datasets.extend(usa["datasets"])
            sources.extend(us_links(normalized))

        elif country == "EU":
            eu = await lookup_europe(client, normalized, req.eu_country)
            vehicle = eu.get("vehicle")
            registry_source = f"eu_{eu.get('eu_country')}"
            datasets.extend(eu["datasets"])
            sources.extend(eu_links(normalized, eu.get("eu_country") or "NL"))
            vin = None
            if vehicle:
                vin = vehicle.get("vin") or vehicle.get("chassisnummer")
            if vin:
                usa = await lookup_usa(client, str(vin), vehicle)
                datasets.extend(usa["datasets"])

        elif country == "CN":
            cn = lookup_china(normalized, query_type)
            datasets.extend(cn["datasets"])
            sources.extend(SourceLink(**s) if not isinstance(s, SourceLink) else s for s in cn["sources"])

        else:
            extra["limitations"].append("לא זוהתה מדינה — נסו לבחור ידנית.")

    flags = _flags_il(vehicle, extra, datasets) if country == "IL" else []
    magazine = None
    image: VehicleImage | None = None
    similar = [SimilarCar(**row) for row in extra.get("similar") or []]
    if vehicle:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}) as media:
            magazine, image = await asyncio.gather(
                fetch_auto_magazine(media, vehicle),
                fetch_vehicle_image(media, vehicle),
            )
        sources[0:0] = editorial_links(vehicle)
    extra["magazine"] = magazine.model_dump() if magazine else None
    extra["market"] = estimate_market(vehicle, datasets, extra).model_dump()
    fields = build_buyer_fields(vehicle, datasets, extra)
    summary = build_buyer_summary(
        vehicle=vehicle,
        flags=flags,
        extra=extra,
        magazine=magazine,
        forum_url=forum_search_url(vehicle) if vehicle else None,
        fields=fields,
    )
    extra["buyer_blurb"] = summary.blurb
    prompt = build_prompt(
        query=req.query,
        normalized=normalized,
        country=country,
        vehicle=vehicle,
        registry_source=registry_source,
        datasets=datasets,
        sources=sources,
        flags=flags,
        extra=extra,
        language=req.language,
    )
    return VehicleReport(
        query=req.query,
        normalized=format_il_plate(normalized) if country == "IL" else normalized,
        query_type=query_type if query_type in {"plate", "vin"} else "unknown",
        country=country,
        vehicle=vehicle,
        registry_source=registry_source,
        datasets=datasets,
        sources=sources,
        flags=flags,
        stats={
            "model_count": extra.get("model_count"),
            "model_year_count": extra.get("model_year_count"),
            "public_model_count": extra.get("public_model_count"),
            "is_public_fleet": extra.get("is_public_fleet"),
            "public_kind": extra.get("public_kind"),
            "ownership_summary": extra.get("ownership_summary"),
        },
        prompt=prompt,
        limitations=extra["limitations"],
        fetched_at=datetime.now(timezone.utc).isoformat(),
        buyer_fields=fields,
        buyer_summary=summary,
        similar_cars=similar,
        image=image,
        version=APP_VERSION,
    )
