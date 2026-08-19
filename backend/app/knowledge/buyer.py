from __future__ import annotations

from datetime import date, datetime
from typing import Any

from ..knowledge.field_guides import GUIDES, as_text, field_guide
from ..knowledge.model_forums import match_model_knowledge
from ..models import BuyerField, BuyerSummary, DatasetHit, MagazineCard


KEY_SPEC_KEYS = [
    ("tozeret_nm", "יצרן"),
    ("kinuy_mishari", "דגם"),
    ("shnat_yitzur", "שנה"),
    ("tzeva_rechev", "צבע"),
    ("sug_delek_nm", "דלק"),
    ("baalut", "בעלות נוכחית"),
    ("tokef_dt", "תוקף טסט / רישיון"),
    ("mivchan_acharon_dt", "טסט אחרון"),
    ("kvutzat_zihum", "קבוצת זיהום"),
    ("ramat_gimur", "רמת גימור"),
    ("misgeret", "שילדה"),
    ("moed_aliya_lakvish", "עלייה לכביש"),
]

DRY_SKIP = {"_id"}


def _parse_date(value: object) -> date | None:
    if value is None or value == "":
        return None
    text = str(value).strip()[:10]
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text.replace(".", "-")[:10], fmt).date()
        except ValueError:
            continue
    if text.isdigit() and len(text) == 8:
        try:
            return datetime.strptime(text, "%Y%m%d").date()
        except ValueError:
            return None
    return None


def test_days_left(vehicle: dict[str, Any] | None) -> int | None:
    if not vehicle:
        return None
    d = _parse_date(vehicle.get("tokef_dt"))
    if not d:
        return None
    return (d - date.today()).days


def risk_score(flags: list[dict[str, str]], extra: dict[str, Any]) -> tuple[int, str]:
    score = 12
    for flag in flags:
        level = flag.get("level")
        if level == "alert":
            score += 22
        elif level == "warn":
            score += 12
        else:
            score += 5
    if extra.get("is_public_fleet"):
        score += 15
    score = max(5, min(95, score))
    if score >= 65:
        label = "סיכון גבוה לקונה — אל תוותרו על מוסך בלתי תלוי"
    elif score >= 40:
        label = "סיכון בינוני — יש דגלים שחייבים לברר לפני מקדמה"
    else:
        label = "סיכון מתון יחסית — עדיין חובה בדיקה פיזית ומסמכים"
    return score, label


def build_buyer_fields(
    vehicle: dict[str, Any] | None,
    datasets: list[DatasetHit],
    extra: dict[str, Any],
) -> list[BuyerField]:
    ownership = extra.get("ownership_summary") or {}
    timeline = ownership.get("timeline") or []
    mileage = next((d for d in datasets if d.dataset == "mileage"), None)
    km_val = None
    if mileage and mileage.records:
        row = mileage.records[0]
        for k in ("kilometer", "KM", "km", "kilometraz", "kilometrazh"):
            if row.get(k) not in (None, ""):
                km_val = str(row.get(k))
                break
        if km_val is None:
            km_val = "יש רשומת שינוי מבנה/ק״מ — פתחו פירוט"

    fields: list[BuyerField] = []
    for key, label in KEY_SPEC_KEYS:
        val = as_text((vehicle or {}).get(key)) if vehicle else None
        fields.append(
            BuyerField(
                key=key,
                label=label,
                value=val,
                found=bool(val),
                group="key",
                guide=field_guide(key),
            )
        )
    fields.append(
        BuyerField(
            key="owners",
            label="העברות בעלות (סוג, בלי שם בעלים)",
            value=str(len(timeline)) if timeline else None,
            found=bool(timeline),
            group="key",
            guide=GUIDES["owners"],
        )
    )
    fields.append(
        BuyerField(
            key="km",
            label="קילומטראז׳",
            value=km_val,
            found=bool(km_val),
            group="key",
            guide=GUIDES["km"],
        )
    )
    fields.append(
        BuyerField(
            key="gear",
            label="גיר",
            value=None,
            found=False,
            group="key",
            guide=GUIDES["gear"],
        )
    )
    engine = as_text((vehicle or {}).get("degem_manoa")) if vehicle else None
    fields.append(
        BuyerField(
            key="engine",
            label="קוד מנוע",
            value=engine,
            found=bool(engine),
            group="key",
            guide=GUIDES["engine"],
        )
    )
    for key, label, found in (
        ("accidents", "היסטוריית תאונות", False),
        ("levy", "מחירון לוי יצחק", False),
        ("pledges", "שעבוד / עיקול", False),
        ("stolen", "גניבה", False),
        ("insurance", "עלות ביטוח משוערת", False),
    ):
        fields.append(
            BuyerField(key=key, label=label, value=None, found=found, group="key", guide=GUIDES[key])
        )

    if vehicle:
        used = {f.key for f in fields}
        for key, val in vehicle.items():
            if key in used or key in DRY_SKIP or str(key).startswith("_"):
                continue
            text = as_text(val)
            fields.append(
                BuyerField(
                    key=str(key),
                    label=str(key),
                    value=text,
                    found=bool(text),
                    group="dry",
                    guide=field_guide(str(key)),
                )
            )
    return fields


def build_buyer_summary(
    *,
    vehicle: dict[str, Any] | None,
    flags: list[dict[str, str]],
    extra: dict[str, Any],
    magazine: MagazineCard | None,
    forum_url: str | None,
    fields: list[BuyerField],
) -> BuyerSummary:
    found = [f"{f.label}: {f.value}" for f in fields if f.group == "key" and f.found and f.value]
    missing = [f.label for f in fields if f.group == "key" and not f.found]
    score, label = risk_score(flags, extra)
    days = test_days_left(vehicle)
    make = (vehicle or {}).get("tozeret_nm") or (vehicle or {}).get("Make") or "הרכב"
    model = (vehicle or {}).get("kinuy_mishari") or (vehicle or {}).get("Model") or ""
    year = (vehicle or {}).get("shnat_yitzur") or (vehicle or {}).get("ModelYear") or ""
    if vehicle:
        headline = f"{make} {model} {year}".strip() + " — זה מה שחשוב לקונה לפני שמגיעים למגרש."
    else:
        headline = "לא נמצאה רשומת רישום. אפשר עדיין לפתוח מקורות ידניים ולהעתיק פרומפט."
    knowledge = match_model_knowledge(vehicle)
    ideas = [
        "בדקו כמה ימים נשארו לטסט — טסט קרוב הוא מנוף הנחה, טסט רחוק לא מחליף בדיקת מוסך.",
        "בקארספורום חפשו את הדגם+שנה לפני הפגישה: שרשורי «אל תקנו» שווים זהב.",
        "השוו פרמיית ביטוח לפי גיל/עיר לפני שמתאהבים במחיר המודעה.",
        "אם יש החכר/השכרה בציר הבעלות — דרשו דוח טיפולים ונזקים בכתב, לא בעל-פה.",
        "אין מאגר תאונות לפי לוחית: צבע, מירווחים, ודוח שמאי בלתי תלוי הם התחליף.",
    ]
    if knowledge:
        ideas.insert(0, "לדגם הזה יש תקלות כרוניות ידועות — הן מופיעות בתקציר ובפרומפט ל־LLM.")
    if days is not None and days < 60:
        ideas.insert(0, f"תוקף הרישיון בעוד {days} ימים — תקציבו טסט או הורידו מחיר בהתאם.")
    return BuyerSummary(
        headline=headline,
        found=found[:12],
        missing=missing,
        risk_score=score,
        risk_label=label,
        test_days=days,
        magazine=magazine,
        forum_url=forum_url,
        ideas=ideas[:5],
    )
