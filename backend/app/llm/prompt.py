from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..config import FIELD_LABELS_HE
from ..knowledge.model_forums import match_model_knowledge
from ..models import DatasetHit, SourceLink
from ..normalize import format_il_plate


def _ds(datasets: list[DatasetHit], key: str) -> DatasetHit | None:
    for item in datasets:
        if item.dataset == key:
            return item
    return None


def _he_fields(vehicle: dict[str, Any]) -> list[str]:
    lines = []
    for key, label in FIELD_LABELS_HE.items():
        if key in vehicle and vehicle[key] not in (None, ""):
            lines.append(f"- {label}: {vehicle[key]}")
    return lines


def build_prompt(
    *,
    query: str,
    normalized: str,
    country: str,
    vehicle: dict[str, Any] | None,
    registry_source: str | None,
    datasets: list[DatasetHit],
    sources: list[SourceLink],
    flags: list[dict[str, str]],
    extra: dict[str, Any],
    language: str = "he",
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    knowledge = match_model_knowledge(vehicle)
    ownership = _ds(datasets, "ownership")
    mileage = _ds(datasets, "mileage")
    recalls = _ds(datasets, "hagbalat_recall")
    public = _ds(datasets, "public_vehicles")
    nhtsa_recalls = _ds(datasets, "nhtsa_recalls")
    nhtsa_complaints = _ds(datasets, "nhtsa_complaints")

    plate_fmt = format_il_plate(normalized) if country == "IL" else normalized
    vin = None
    if vehicle:
        vin = vehicle.get("misgeret") or vehicle.get("VIN") or vehicle.get("vin")

    facts: list[str] = [
        f"תאריך הדוח: {now}",
        f"מדינה: {country}",
        f"שאילתה מקורית: {query}",
        f"מזהה מנורמל: {plate_fmt}",
        f"VIN/שילדה: {vin or 'לא ידוע'}",
        f"מקור רישום: {registry_source or 'לא נמצא'}",
    ]
    if vehicle:
        facts.extend(_he_fields(vehicle))
    if extra.get("model_count") is not None:
        facts.append(f"- כמה כלי רכב פעילים מאותו דגם בישראל: {extra['model_count']}")
    if extra.get("model_year_count") is not None:
        facts.append(
            f"- כמה כלי רכב פעילים מאותו דגם+שנה בישראל: {extra['model_year_count']}"
        )
    if extra.get("public_model_count") is not None:
        facts.append(
            f"- כמה כלי רכב ציבוריים (מוניות/הסעות) מאותו דגם: {extra['public_model_count']}"
        )
    if extra.get("buyer_blurb"):
        facts.append(f"- תקציר קנייתי לרכב הספציפי: {extra['buyer_blurb']}")
    if extra.get("is_public_fleet"):
        facts.append(
            f"- הרכב במאגר ציבורי פעיל כ: {extra.get('public_kind') or 'מונית/הסעות'}."
        )
    summary = extra.get("ownership_summary") or {}
    if summary.get("timeline"):
        facts.append(f"- ציר בעלות (סוג בלבד, בלי שם חברה): {summary['timeline']}")
        facts.append(
            "- ליסינג/השכרה: "
            + ("היה החכר/ליסינג. " if summary.get("had_lease") else "")
            + ("היה השכרה. " if summary.get("had_rental") else "")
            + ("עבר אצל סוחר. " if summary.get("had_dealer") else "")
            or "לא סומן צי."
        )
    if ownership and ownership.records:
        facts.append(f"- מספר רשומות בעלות/העברות: {len(ownership.records)}")
        facts.append(f"- פירוט בעלות: {ownership.records[:12]}")
    if mileage and mileage.records:
        facts.append(f"- קילומטראז׳ / שינוי מבנה: {mileage.records[:8]}")
    if recalls and recalls.records:
        facts.append(f"- קריאות תיקון פתוחות לפי לוחית: {recalls.records}")
    if public and public.records:
        facts.append(f"- רשומת רכב ציבורי: {public.records}")
    if nhtsa_recalls and nhtsa_recalls.records:
        facts.append(f"- NHTSA recalls (דגם/שנה): {len(nhtsa_recalls.records)} רשומות")
    if nhtsa_complaints and nhtsa_complaints.records:
        facts.append(f"- NHTSA complaints: {len(nhtsa_complaints.records)} תלונות לדגם/שנה")
    importer = _ds(datasets, "importer_prices")
    archives = _ds(datasets, "listing_archives")
    if importer and importer.records:
        facts.append(f"- מחירון יבואן (מחיר חדש בזמן הייבוא): {importer.records[:6]}")
    elif importer is not None:
        facts.append("- מחירון יבואן: אין רשומה לדגם+שנה — ייתכן יבוא אישי/מקביל.")
    if archives and archives.records:
        facts.append(f"- צילומי Wayback למודעות/דוחות עם הלוחית ב-URL: {archives.records[:8]}")
    elif archives is not None:
        facts.append(
            "- אין צילום Wayback לכתובת שמכילה את הלוחית. "
            "יד2 משתמשת בטוקן (למשל /vehicles/item/ero8kmd1) בלי מספר רישוי ב-URL, "
            "לכן ארכיון האינטרנט לא ניתן לחיפוש לפי לוחית. "
            "היסטוריית מודעות מסחרית: Carzone / Autoboom."
        )
    if flags:
        facts.append("דגלים שעלו באיסוף:")
        for flag in flags:
            facts.append(f"- [{flag.get('level')}] {flag.get('title')}: {flag.get('detail')}")
    if knowledge:
        facts.append("ידע פורומים/דגם (לא נתון ממשלתי, לשיקול דעת):")
        for issue in knowledge.get("issues_he") or []:
            facts.append(f"- {issue}")
    mag = extra.get("magazine") or {}
    if mag.get("fetched") and mag.get("summary"):
        facts.append(f"- מגזין אוטו ({mag.get('url')}): {mag.get('summary')}")
        for issue in mag.get("known_issues") or []:
            facts.append(f"- תקלה/חיסרון מאוטו: {issue}")
    elif mag.get("url"):
        facts.append(f"- קישור למגזין אוטו לדגם: {mag.get('url')} (לא נשלף תקציר חי)")
    market = extra.get("market") or {}
    if market.get("price_story"):
        facts.append(f"- מחיר: {market['price_story']}")
    if market.get("insurance_story"):
        facts.append(f"- ביטוח: {market['insurance_story']}")

    source_lines = "\n".join(
        f"- {s.name} ({s.status}): {s.url} — {s.notes}" for s in sources
    )

    limitations = extra.get("limitations") or []
    limit_txt = "\n".join(f"- {x}" for x in limitations)

    he = f"""אתה יועץ קניית רכב משומש זהיר, ציני-בצורה-בריאה, ולא סוכן מכירות.
המטרה: לעזור לקונה ישראלי (או בינלאומי) לא לקנות חתול בשק.

## כללי ברזל
- אל תמציא נתונים שלא מופיעים בדוח. אם חסר — כתוב «לא ידוע, חובה לבדוק».
- מאגרי תאונות ציבוריים בישראל הם סטטיסטיים ולא לפי לוחית (פרטיות). אי-הופעה ≠ לא היה תאונה.
- מחירון לוי יצחק אינו זמין ב-API. אל תמציא מחיר מחירון. תן טווח שוק רק כהשערה עם סייג.
- קריאת תיקון פתוחה, בעלות ליסינג/השכרה/מונית, קבוצת זיהום גבוהה, יבוא ארה״ב, וקילומטראז׳ חסר — אלה דגלים, לא פסילה אוטומטית.
- הבחן בין עובדה (ממאגר) לבין השערת פורומים.

## נתוני הרכב שנאספו
{chr(10).join(facts)}

## מקורות לבדיקה ידנית
{source_lines}

## מגבלות האיסוף
{limit_txt or "- אין"}

## מה אני רוצה שתחזיר (בעברית, ממוספר, חד)
1. **תמונת מצב בפסקה אחת** — מה הרכב הזה כנראה, ומה הסיכון העיקרי.
2. **שאלות למוכר — אל תוותר** (לפחות 12). כלול: מקור הרכב, ליסינג/השכרה/מונית/הסעות, מספר בעלים, תאונות/שמאות, טיפולים במוסך מורשה, החלפת רכיבים יקרים, סיבת מכירה, האם המחיר כולל טסט והעברת בעלות, האם יש שעבוד/עיקול, האם המפתחות מקוריים, היסטוריית צבע/פח.
3. **מה לבדוק במוסך בלתי תלוי** לפני מקדמה (לא מוסך של המוכר). פרוט לפי דגם אם אפשר: מנוע, גיר, שרשרת תזמון, קירור, מזגן, שלדה, חלודה, סריקת תקלות יצרן, דליפות שמן, אחידות צמיגים, עשן, בדיקת תאוצה.
4. **אם זה ליסינג / חברת השכרה / צי** — מה לבקש בכתב (דוח טיפולים מלא, היסטוריית נזקים, האם היה בצי תפעולי, כמה נהגים, האם היתה גניבה/פריצה, האם הוחלפו יחידות ניהול).
5. **מוניות והסעות** — האם הדגם+מספר מקומות נפוץ כמונית/הסעות בישראל, ומה המשמעות לקילומטראז׳ ולבלאי. אם הרכב במאגר ציבורי — התייחס לזה במפורש.
6. **קריאות תיקון** — מה חייבים לוודא שתוקן, כולל NHTSA אם זה מפרט אמריקאי.
7. **מחיר** — לוי יצחק לא זמין ב-API. השתמשו במחירון יבואן + שיערוך הפחת שסופק, מחירון העם, והשוואת יד2 ידנית. אל תמציאו מחירון לוי.
8. **ביטוח** — אין הצעת מחיר אמיתית. ציינו את השיערוך הגס ושלחו להשוואה בוובי. אל תבטיחו פרמיה.
9. **דגלים אדומים לעסקה** — מתי לקום וללכת.
10. **רשימת מסמכים** — רישיון, טסט, ביטוח, דוח שמאי, ייפוי כוח, אישור העדר שעבוד, חשבוניות טיפולים.
11. **שאלות פורומים לדגם הזה** — תקלות כרוניות, שנות מודל בעייתיות, עלויות אחזקה בארץ, חלפים.

ענה כאילו הקונה עומד מול המוכר מחר בבוקר. היה ספציפי למספר הרישוי ולנתונים למעלה, לא כללי.
"""
    if language == "en":
        return he.replace("ענה כאילו", "Answer as if").replace("בעברית, ממוספר, חד", "in the user's language, numbered, sharp")
    if language == "zh":
        return (
            "你是谨慎的二手车顾问。不要编造数据。根据下列已采集的车辆事实，"
            "给出卖家问题清单、独立检修清单、租赁公司该要的文件、召回、价格谈判和红旗。"
            "用简体中文回答。\n\n" + he
        )
    return he
