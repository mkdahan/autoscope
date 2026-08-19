from __future__ import annotations

from urllib.parse import quote
from datetime import date
from typing import Any

from ..models import DatasetHit, MarketEstimate

MOT_PEOPLE_PRICE = "https://carlistprice.mot.gov.il/"
YAD2_CARS = "https://www.yad2.co.il/vehicles/cars"
WOBI = "https://www.wobi.co.il/"
INSURANCE_10B = "https://10b.co.il/compulsory/"
TAX_USE_CAR = "https://www.misim.gov.il/mm_usecar10/UseCarScreen.aspx"
LEVI_SITE = "https://levi-itzhak.co.il/"
LEVI_PLAY = "https://play.google.com/store/apps/details?id=com.levinew.app"
LEVI_IOS = "https://apps.apple.com/il/app/id1478184705"

# Knesset Research (MMM), premiums paid 2023 — national average, not a quote.
HOVA_AVG_2023 = 3508
MAKIF_AVG_2023 = 12150

# Official MOT licensing fee table, April 2026–March 2027, private ≤3.5t.
# Source: gov.il procedure 01/2026 / MOT fee notice.
LICENSE_GROUPS = (
    (117_000, 1),
    (141_000, 2),
    (167_000, 3),
    (188_000, 4),
    (244_000, 5),
    (347_000, 6),
    (10**12, 7),
)
LICENSE_FEES = {
    # group: {band: fee}  bands: 2024+, 2021-23, 2017-20, <=2016
    1: (1266, 1109, 972, 849),
    2: (1610, 1404, 1230, 1076),
    3: (1941, 1698, 1487, 1297),
    4: (2315, 1968, 1674, 1422),
    5: (2651, 2184, 1802, 1490),
    6: (3764, 2823, 2117, 1585),
    7: (5364, 3753, 2627, 1840),
}
RADIO_FEE = 135


def ils(n: int) -> str:
    return f"{n:,} ₪"


def _year(vehicle: dict[str, Any] | None) -> int | None:
    raw = (vehicle or {}).get("shnat_yitzur") or (vehicle or {}).get("ModelYear")
    try:
        y = int(raw)
    except (TypeError, ValueError):
        return None
    if 1950 <= y <= date.today().year + 1:
        return y
    return None


def _age(vehicle: dict[str, Any] | None) -> int | None:
    y = _year(vehicle)
    if y is None:
        return None
    return max(0, date.today().year - y)


def importer_new_price(datasets: list[DatasetHit]) -> tuple[int | None, str]:
    hit = next((d for d in datasets if d.dataset == "importer_prices"), None)
    if not hit:
        return None, ""
    prices: list[int] = []
    names: list[str] = []
    for row in hit.records:
        raw = row.get("mehir")
        try:
            n = int(raw)
        except (TypeError, ValueError):
            continue
        if n > 0:
            prices.append(n)
            kinuy = str(row.get("kinuy_mishari") or "").strip()
            if kinuy:
                names.append(kinuy)
    if not prices:
        return None, ""
    mid = sorted(prices)[len(prices) // 2]
    extra = f" ({len(prices)} רמות גימור במאגר)" if len(prices) > 1 else ""
    return mid, extra


def license_fee_from_new(new_price: int, year: int | None) -> int | None:
    group = 7
    for cap, g in LICENSE_GROUPS:
        if new_price <= cap:
            group = g
            break
    y = year or 0
    if y >= 2024:
        band = 0
    elif y >= 2021:
        band = 1
    elif y >= 2017:
        band = 2
    else:
        band = 3
    return LICENSE_FEES[group][band] + RADIO_FEE


def estimate_used_range(
    new_price: int,
    age: int,
    extra: dict[str, Any],
    vehicle: dict[str, Any] | None,
) -> tuple[int, int]:
    # Rule-of-thumb Israeli retail decay — not Levi Yitzhak.
    factor = max(0.12, 0.86**max(age, 0))
    mid = new_price * factor
    own = extra.get("ownership_summary") or {}
    if own.get("had_rental") or "השכרה" in str((vehicle or {}).get("baalut") or ""):
        mid *= 0.86
    elif own.get("had_lease") or any(x in str((vehicle or {}).get("baalut") or "") for x in ("ליסינג", "החכר")):
        mid *= 0.93
    tozeret = str((vehicle or {}).get("tozeret_nm") or "")
    if "ארהב" in tozeret or "ארה״ב" in tozeret:
        mid *= 0.90
    if extra.get("is_public_fleet"):
        mid *= 0.70
    low = int(round(mid * 0.82 / 500) * 500)
    high = int(round(mid * 1.18 / 500) * 500)
    return max(3000, low), max(low + 1000, high)


def estimate_insurance(
    vehicle: dict[str, Any] | None,
    extra: dict[str, Any],
    new_price: int | None,
    age: int | None,
) -> tuple[int, int, int, int]:
    hova = float(HOVA_AVG_2023)
    makif = float(MAKIF_AVG_2023)
    a = age if age is not None else 8
    makif *= max(0.42, 1.0 - a * 0.035)
    zihum = (vehicle or {}).get("kvutzat_zihum")
    try:
        z = int(zihum)
    except (TypeError, ValueError):
        z = None
    if z is not None:
        if z >= 13:
            hova *= 1.14
            makif *= 1.16
        elif z <= 3:
            hova *= 0.92
            makif *= 0.94
    fuel = str((vehicle or {}).get("sug_delek_nm") or "")
    if "חשמל" in fuel:
        hova *= 0.95
        makif *= 1.16
    elif "היבריד" in fuel:
        hova *= 0.93
        makif *= 1.04
    tozeret = str((vehicle or {}).get("tozeret_nm") or "")
    if "ארהב" in tozeret or "ארה״ב" in tozeret:
        makif *= 1.12
    own = extra.get("ownership_summary") or {}
    if extra.get("is_public_fleet"):
        hova *= 1.35
        makif *= 1.40
    elif own.get("had_rental"):
        hova *= 1.18
        makif *= 1.22
    if new_price and new_price >= 280_000:
        makif *= 1.12
        hova *= 1.06
    # Driver age/city unknown → wide band, not a quote.
    h_lo = int(round(hova * 0.72 / 50) * 50)
    h_hi = int(round(hova * 1.55 / 50) * 50)
    m_lo = int(round(makif * 0.65 / 100) * 100)
    m_hi = int(round(makif * 1.55 / 100) * 100)
    return h_lo, h_hi, m_lo, m_hi


def estimate_market(
    vehicle: dict[str, Any] | None,
    datasets: list[DatasetHit],
    extra: dict[str, Any],
) -> MarketEstimate:
    new_price, trim_note = importer_new_price(datasets)
    age = _age(vehicle)
    year = _year(vehicle)
    used_low = used_high = None
    license_fee = None
    if new_price and age is not None:
        used_low, used_high = estimate_used_range(new_price, age, extra, vehicle)
    if new_price:
        license_fee = license_fee_from_new(new_price, year)

    bits: list[str] = [
        "אי אפשר לשלוף את מחירון לוי יצחק אוטומטית: זה מוצר קנייני בלי API ובלי קובץ טבלה ציבורי — גם לא ברשות הדואר, גם לא ב־data.gov.il.",
        "האפליקציה הרשמית רצה בטלפון (אנדרואיד / אייפון) ובמק עם שבב Apple. אין גרסת דפדפן שאפשר להטמיע, ואין VM של אנדרואיד בתוך אוטוסקופ (זה מתקין כבד, וגרידה מהאפליקציה אסורה).",
        "מה כן אפשר: לפתוח את האפליקציה או את האתר הרשמי, לבדוק לפי לוחית, ולהדביק את המחיר למטה אצלנו; מחירון העם של משרד התחבורה (עסקאות מדווחות); חיפוש מודעות ביד2 לפי דגם (יד2 בלי API, בלי גרידה).",
    ]
    if new_price:
        bits.append(
            f"במאגר הממשלתי הפתוח כן יש מחירון יבואן — מחיר כשהרכב היה חדש, לא מחירון לוי: {ils(new_price)}{trim_note}."
        )
        if used_low and used_high:
            bits.append(
                f"שיערוך יד-שנייה גס לפי פחת טיפוסי לגיל {age}: {ils(used_low)}–{ils(used_high)} "
                "(השערה בלבד, לא לוי יצחק ולא מחיר מודעה)."
            )
        bits.append(f"רשות המסים — שווי שימוש לרכב צמוד: 2.48% ממחיר חדש לחודש ({TAX_USE_CAR}).")
    else:
        bits.append(
            "לדגם+שנה הזה אין גם מחירון יבואן במאגר הממשלתי (נפוץ ביבוא אישי/מקביל). נשארות האפליקציה הרשמית, מחירון העם, ויד2."
        )

    if license_fee:
        bits.append(f"אגרת רישוי שנתית לפי טבלת משרד התחבורה אפריל 2026: כ־{ils(license_fee)} (כולל אגרת רדיו).")

    h_lo = h_hi = m_lo = m_hi = None
    ins_bits = [
        "אין מאגר פרמיות לפי לוחית. חברות הביטוח מתמחרות לפי נהג (גיל, עיר, עבר תביעות) יותר מאשר לפי הרכב.",
        f"ממוצע ארצי שפורסם (מחקר כנסת, פרמיות 2023): חובה {ils(HOVA_AVG_2023)}, מקיף {ils(MAKIF_AVG_2023)}.",
    ]
    if vehicle:
        h_lo, h_hi, m_lo, m_hi = estimate_insurance(vehicle, extra, new_price, age)
        ins_bits.append(
            f"שיערוך גס לרכב הזה (בלי גיל נהג): חובה {ils(h_lo)}–{ils(h_hi)}, "
            f"מקיף {ils(m_lo)}–{ils(m_hi)} לשנה. זה לא הצעת מחיר."
        )
        ins_bits.append(f"השוואה אמיתית: וובי ({WOBI}) או 10 ביטוח ({INSURANCE_10B}).")

    make = str((vehicle or {}).get("tozeret_nm") or "")
    model = str((vehicle or {}).get("kinuy_mishari") or "")
    year_s = str(year or "")
    yad2 = f"{YAD2_CARS}?info={quote(f'{make} {model} {year_s}'.strip())}"

    return MarketEstimate(
        importer_new=new_price,
        used_low=used_low,
        used_high=used_high,
        license_fee=license_fee,
        hova_low=h_lo,
        hova_high=h_hi,
        makif_low=m_lo,
        makif_high=m_hi,
        price_story=" ".join(bits),
        insurance_story=" ".join(ins_bits),
        price_title="מחירון לוי יצחק — אי אפשר לשלוף אוטומטית",
        yad2_url=yad2,
        mot_price_url=MOT_PEOPLE_PRICE,
        insurance_url=WOBI,
        levi_site_url=LEVI_SITE,
        levi_play_url=LEVI_PLAY,
        levi_ios_url=LEVI_IOS,
    )
