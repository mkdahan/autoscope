from __future__ import annotations

from datetime import date, datetime
from typing import Any

from ..knowledge.field_guides import GUIDES, as_text, field_guide
from ..knowledge.market import estimate_market, ils
from ..knowledge.model_forums import match_model_knowledge
from ..models import BuyerField, BuyerSummary, DatasetHit, MagazineCard
from ..normalize import format_il_plate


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


def _v(vehicle: dict[str, Any] | None, *keys: str) -> str:
    for key in keys:
        text = as_text((vehicle or {}).get(key))
        if text:
            return text
    return ""


def _short(text: str, limit: int = 110) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(".,;:") + "…"


def build_buyer_blurb(
    *,
    vehicle: dict[str, Any] | None,
    flags: list[dict[str, str]],
    extra: dict[str, Any],
    magazine: MagazineCard | None,
    fields: list[BuyerField],
    days: int | None,
) -> str:
    """A few words about this exact plate — not generic buying advice."""
    if not vehicle:
        return "ללוחית הזו אין רשומת רישום פעילה, אז אין תקציר על הרכב עצמו — רק קישורים ידניים."

    make = _v(vehicle, "tozeret_nm", "Make")
    model = _v(vehicle, "kinuy_mishari", "Model")
    year = _v(vehicle, "shnat_yitzur", "ModelYear")
    color = _v(vehicle, "tzeva_rechev")
    fuel = _v(vehicle, "sug_delek_nm")
    trim = _v(vehicle, "ramat_gimur")
    baalut = _v(vehicle, "baalut")
    plate = _v(vehicle, "mispar_rechev")
    if plate:
        plate = format_il_plate(plate) or plate
    identity = " ".join(p for p in (make, model, year) if p) or "הרכב"
    traits = [t for t in (color, fuel) if t]
    if trim:
        traits.append(f"גימור {trim}")
    lead = f"{identity}, {', '.join(traits)}" if traits else identity
    if plate:
        lead = f"{lead} (לוחית {plate})"

    facts: list[str] = []
    if baalut:
        facts.append(f"בעלות נוכחית {baalut}")
    timeline = (extra.get("ownership_summary") or {}).get("timeline") or []
    if timeline:
        facts.append(f"{len(timeline)} העברות ברישום")
    km = next((f.value for f in fields if f.key == "km" and f.found and f.value), None)
    if km and "יש רשומת" not in str(km):
        facts.append(f"ק״מ {km}")
    if days is not None:
        if days < 0:
            facts.append(f"הטסט פג לפני {abs(days)} ימים")
        elif days < 60:
            facts.append(f"טסט בעוד {days} ימים בלבד")
        else:
            facts.append(f"{days} ימים לטסט")
    if extra.get("is_public_fleet"):
        facts.append(f"רשום כרכב ציבורי ({extra.get('public_kind') or 'צי'})")

    kicker = ""
    knowledge = match_model_knowledge(vehicle)
    issues = list((knowledge or {}).get("issues_he") or [])
    if magazine and magazine.known_issues:
        issues = list(magazine.known_issues) + issues
    if extra.get("is_public_fleet"):
        kicker = "לא עסקת פרטי טיפוסית."
    elif issues:
        kicker = _short(str(issues[0]), 140)
        if kicker[-1:] not in ".!?…":
            kicker += "."
    else:
        alert = next((f for f in flags if f.get("level") == "alert"), None)
        warn = next((f for f in flags if f.get("level") == "warn"), None)
        pick = alert or warn
        if pick:
            kicker = _short(str(pick.get("title") or ""), 80)
            if kicker[-1:] not in ".!?…":
                kicker += "."

    parts = [lead + "."]
    if facts:
        parts.append(", ".join(facts) + ".")
    if kicker:
        parts.append(kicker)
    return " ".join(parts)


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
    market = extra.get("market") or {}
    if not market:
        est = estimate_market(vehicle, datasets, extra)
        market = est.model_dump()
        extra["market"] = market

    fields.append(
        BuyerField(
            key="levy",
            label="מחירון לוי יצחק",
            value=None,
            found=False,
            group="key",
            guide=GUIDES["levy"],
        )
    )
    if market.get("importer_new"):
        fields.append(
            BuyerField(
                key="importer_price",
                label="מחירון יבואן (כחדש — לא לוי)",
                value=ils(int(market["importer_new"])),
                found=True,
                group="key",
                guide=GUIDES["levy"],
            )
        )
    if market.get("license_fee"):
        fields.append(
            BuyerField(
                key="license_fee",
                label="אגרת רישוי שנתית",
                value=f"{ils(int(market['license_fee']))} (טבלת משרד התחבורה 4/2026, כולל רדיו)",
                found=True,
                group="key",
                guide=field_guide("license_fee"),
            )
        )
    ins_val = None
    if market.get("hova_low") is not None:
        ins_val = (
            f"חובה {ils(int(market['hova_low']))}–{ils(int(market['hova_high']))} · "
            f"מקיף {ils(int(market['makif_low']))}–{ils(int(market['makif_high']))} / שנה (שיערוך, לא הצעה)"
        )
    fields.append(
        BuyerField(
            key="insurance",
            label="ביטוח — שיערוך גס",
            value=ins_val,
            found=bool(ins_val),
            group="key",
            guide=GUIDES["insurance"],
        )
    )
    for key, label in (
        ("accidents", "היסטוריית תאונות"),
        ("pledges", "שעבוד / עיקול"),
        ("stolen", "גניבה"),
    ):
        fields.append(
            BuyerField(key=key, label=label, value=None, found=False, group="key", guide=GUIDES[key])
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
        headline = f"{make} {model} {year}".strip()
    else:
        headline = "לא נמצאה רשומת רישום. אפשר עדיין לפתוח מקורות ידניים ולהעתיק פרומפט."
    blurb = build_buyer_blurb(
        vehicle=vehicle,
        flags=flags,
        extra=extra,
        magazine=magazine,
        fields=fields,
        days=days,
    )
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
        blurb=blurb,
        found=found[:12],
        missing=missing,
        risk_score=score,
        risk_label=label,
        test_days=days,
        magazine=magazine,
        forum_url=forum_url,
        ideas=ideas[:5],
        price_story=str((extra.get("market") or {}).get("price_story") or ""),
        insurance_story=str((extra.get("market") or {}).get("insurance_story") or ""),
        price_title=str((extra.get("market") or {}).get("price_title") or "מחירון לוי יצחק — אי אפשר לשלוף אוטומטית"),
        yad2_url=(extra.get("market") or {}).get("yad2_url"),
        mot_price_url=(extra.get("market") or {}).get("mot_price_url"),
        insurance_url=(extra.get("market") or {}).get("insurance_url"),
        levi_site_url=(extra.get("market") or {}).get("levi_site_url"),
        levi_play_url=(extra.get("market") or {}).get("levi_play_url"),
        levi_ios_url=(extra.get("market") or {}).get("levi_ios_url"),
    )
