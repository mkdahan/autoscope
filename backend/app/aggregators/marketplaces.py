from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..models import SourceLink
from ..normalize import format_il_plate


def il_marketplace_links(plate: str, vehicle: dict[str, Any] | None) -> list[SourceLink]:
    dashed = format_il_plate(plate)
    make = str((vehicle or {}).get("tozeret_nm") or "")
    model = str((vehicle or {}).get("kinuy_mishari") or "")
    year = (vehicle or {}).get("shnat_yitzur")
    year_s = str(int(year)) if isinstance(year, (int, float)) else ""
    q = quote(f"{make} {model} {year_s}".strip())

    return [
        SourceLink(
            id="gov_collector",
            name="משרד התחבורה — מאגר רישוי",
            category="official",
            url="https://www.gov.il/he/departments/dynamiccollectors/private-and-commercial-vehicles",
            official=True,
            notes="מקור רשמי. הנתונים נשאבים גם דרך data.gov.il.",
            status="live",
        ),
        SourceLink(
            id="data_gov",
            name="data.gov.il — רכבים פרטיים ומסחריים",
            category="official",
            url="https://data.gov.il/dataset/private-and-commercial-vehicles",
            official=True,
            status="live",
        ),
        SourceLink(
            id="carzone",
            name="Carzone — דוח רכב",
            category="report",
            url=f"https://www.carzone.co.il/car-report/{dashed}/",
            notes="דוח מסחרי בתשלום. קישור ישיר לפי לוחית.",
            status="paid",
        ),
        SourceLink(
            id="check_car",
            name="check-car.co.il",
            category="report",
            url="https://www.check-car.co.il/",
            notes="מאתר מתחרה. אין API ציבורי — פתיחה ידנית לפי לוחית.",
            status="paid",
        ),
        SourceLink(
            id="computest",
            name="Computest — בדיקת נתוני הרכב",
            category="inspection",
            url="https://www.computest.co.il/%D7%91%D7%93%D7%99%D7%A7%D7%AA-%D7%A0%D7%AA%D7%95%D7%A0%D7%99-%D7%94%D7%A8%D7%9B%D7%91/",
            notes="בדיקה פיזית/דוח מצב. לא מאגר היסטוריה ממשלתי.",
            status="paid",
        ),
        SourceLink(
            id="yad2_search",
            name="יד2 — חיפוש שוק",
            category="market",
            url=f"https://www.yad2.co.il/vehicles/cars?info={q}",
            notes="אין API רשמי. חיפוש לפי יצרן/דגם/שנה בלבד — לא לפי לוחית, ולא גרידה.",
            status="deeplink",
        ),
        SourceLink(
            id="carwiz",
            name="Carwiz — רכב משומש",
            category="market",
            url=f"https://carwiz.co.il/used-cars?q={q}",
            status="deeplink",
        ),
        SourceLink(
            id="meshumeshet",
            name="משומשת",
            category="market",
            url="https://meshumeshet.com/",
            notes="מאגר מודעות. אין API ציבורי לפי לוחית.",
            status="deeplink",
        ),
        SourceLink(
            id="levi_itzhak",
            name="מחירון לוי יצחק (אפליקציה רשמית בלבד)",
            category="valuation",
            url="https://levi-itzhak.co.il/",
            notes="אין API ואין קובץ טבלה. האפליקציה לא רצה בדפדפן. לא מריצים VM/גרידה.",
            status="unavailable",
        ),
        SourceLink(
            id="levi_play",
            name="לוי יצחק — Google Play (אנדרואיד)",
            category="valuation",
            url="https://play.google.com/store/apps/details?id=com.levinew.app",
            notes="חפשו לפי לוחית באפליקציה, והדביקו את המחיר אצלנו. אין VM של אנדרואיד בתוך אוטוסקופ.",
            status="deeplink",
        ),
        SourceLink(
            id="levi_ios",
            name="לוי יצחק — App Store (אייפון / מק Apple Silicon)",
            category="valuation",
            url="https://apps.apple.com/il/app/id1478184705",
            notes="רשמית באייפון, אייפד, ובמק עם שבב M1 ומעלה.",
            status="deeplink",
        ),
        SourceLink(
            id="mot_people_price",
            name="מחירון העם — משרד התחבורה",
            category="valuation",
            url="https://carlistprice.mot.gov.il/",
            official=True,
            notes="חלופה ממשלתית חינמית: מחיר משוקלל לפי דיווחי מכירה וולונטריים. אין API ציבורי יציב — פותחים באתר.",
            status="deeplink",
        ),
        SourceLink(
            id="importer_prices",
            name="מחירון יבואן (רכב חדש) — data.gov.il",
            category="valuation",
            url="https://data.gov.il/dataset/mehir_yevuan",
            official=True,
            notes="מחיר מחירון כשהרכב היה חדש, לפי יבואן. לא מחיר יד-שנייה.",
            status="live",
        ),
        SourceLink(
            id="wobi",
            name="וובי — השוואת ביטוח רכב",
            category="insurance",
            url="https://www.wobi.co.il/",
            notes="אין API ציבורי לפרמיה לפי לוחית. כאן משווים הצעות אמיתיות לפי נהג+רכב.",
            status="deeplink",
        ),
        SourceLink(
            id="tenb",
            name="10 ביטוח — השוואת חובה",
            category="insurance",
            url="https://10b.co.il/compulsory/",
            status="deeplink",
        ),
        SourceLink(
            id="tax_use_car",
            name="רשות המסים — שווי שימוש לרכב צמוד",
            category="valuation",
            url="https://www.misim.gov.il/mm_usecar10/UseCarScreen.aspx",
            official=True,
            notes="2.48% ממחיר המחירון כחדש לחודש — זה מס, לא מחיר יד-שנייה. רשות הדואר לא מפרסמת מחירון רכב.",
            status="deeplink",
        ),
        SourceLink(
            id="cardna",
            name="CarDNA (שותף רשמי של לוי יצחק)",
            category="report",
            url="https://cardna.co.il/",
            notes="הדרך החוקית היחידה לקבל מחירון לוי + תאונות ביטוח + שעבודים בדוח אחד. בתשלום.",
            status="paid",
        ),
        SourceLink(
            id="opencaril",
            name="OpenCarIL",
            category="official",
            url="https://opencar.nx1xlab.dev/",
            notes="מאגד חינמי של מאגרי משרד התחבורה (ריקול, בעלות, פגום).",
            status="deeplink",
        ),
        SourceLink(
            id="autoboom",
            name="Autoboom — בדיקת רכב / קטלוג",
            category="report",
            url="https://autoboom.co.il/check-car",
            notes="דוח לפי לוחית + חוות דעת דגם. לא מאגר תאונות ממשלתי.",
            status="deeplink",
        ),
        SourceLink(
            id="pledges",
            name="רשם המשכונות — נסח בטוחה",
            category="legal",
            url="https://ica.justice.gov.il/SearchPledge/PledgeBrowse",
            official=True,
            notes="שעבוד/משכון. לרוב לפי ת.ז. של המוכר, לא לפי לוחית. אגרה.",
            status="deeplink",
        ),
        SourceLink(
            id="gov_transfer",
            name="העברת בעלות — ממשל זמין",
            category="legal",
            url="https://www.gov.il/he/service/vehicle_ownership_transfer",
            official=True,
            notes="שעבוד/עיקול קופצים בניסיון העברת בעלות. אל תשלמו לפני שההעברה עוברת.",
            status="deeplink",
        ),
        SourceLink(
            id="kones_yad2",
            name="יד2 — כונס נכסים / רכב מכונס",
            category="legal",
            url="https://konesy2.co.il/cars",
            notes="לוח מודעות כינוס נוכחי. אין חיפוש היסטורי לפי לוחית — רק מה שעומד למכירה עכשיו.",
            status="deeplink",
        ),
        SourceLink(
            id="google_kones_plate",
            name="גוגל — הלוחית + כינוס/משכון",
            category="legal",
            url=f"https://www.google.com/search?q={quote(format_il_plate(plate) + ' כונס נכסים OR משכון OR עיקול רכב')}",
            notes="לפעמים מודעת כינוס ישנה או כתבת בית משפט צצה בחיפוש.",
            status="deeplink",
        ),
        SourceLink(
            id="gov_recalls",
            name="קריאות תיקון — משרד התחבורה",
            category="official",
            url="https://data.gov.il/dataset/recall",
            official=True,
            status="live",
        ),
        SourceLink(
            id="accidents_puf",
            name="הלמ״ס — תאונות עם נפגעים (PUF)",
            category="safety",
            url="https://www.cbs.gov.il/",
            official=True,
            notes="סטטיסטיקה לפי אזור/חומרה — בלי לוחית רישוי (פרטיות).",
            status="deeplink",
        ),
        SourceLink(
            id="cartube",
            name="Cartube — פורום וכתבות",
            category="forum",
            url=f"https://www.google.com/search?q={quote('site:cartube.co.il ' + make + ' ' + model + ' ' + year_s)}",
            notes="תקלות כרוניות, צריכת דלק, יבוא אמריקאי.",
            status="deeplink",
        ),
        SourceLink(
            id="rechavim",
            name="רכבים זה לזה",
            category="forum",
            url=f"https://www.google.com/search?q={quote('site:rechavimzelaze.ovh ' + make + ' ' + model)}",
            notes="פורום קהילתי ישראלי על דגמים ועסקאות.",
            status="deeplink",
        ),
        SourceLink(
            id="tapuz",
            name="תפוז — פורום רכב",
            category="forum",
            url=f"https://www.google.com/search?q={quote('site:tapuz.co.il ' + model + ' תקלות')}",
            status="deeplink",
        ),
        SourceLink(
            id="carcomplaints",
            name="CarComplaints / NHTSA complaints",
            category="forum",
            url=f"https://www.carcomplaints.com/search/?q={quote(make + ' ' + model + ' ' + year_s)}",
            notes="תלונות בעלים בארה״ב — חשוב ליבוא אמריקאי.",
            status="deeplink",
        ),
        SourceLink(
            id="reddit",
            name="Reddit",
            url=f"https://www.google.com/search?q={quote('site:reddit.com ' + make + ' ' + model + ' ' + year_s + ' problems')}",
            category="forum",
            status="deeplink",
        ),
        SourceLink(
            id="euroncap",
            name="Euro NCAP",
            category="safety",
            url="https://www.euroncap.com/",
            notes="דירוג בטיחות לדגם (לא ללוחית).",
            status="deeplink",
        ),
    ]


def us_links(vin: str) -> list[SourceLink]:
    return [
        SourceLink(
            id="nhtsa_vin",
            name="NHTSA VIN Decoder",
            category="official",
            url=f"https://vpic.nhtsa.dot.gov/decoder/",
            official=True,
            status="live",
        ),
        SourceLink(
            id="nhtsa_recalls",
            name="NHTSA Recalls",
            category="official",
            url="https://www.nhtsa.gov/recalls",
            official=True,
            status="live",
        ),
        SourceLink(
            id="safercar",
            name="SaferCar",
            category="official",
            url="https://www.nhtsa.gov/",
            official=True,
            status="deeplink",
        ),
        SourceLink(
            id="nicb",
            name="NICB VINCheck",
            category="theft",
            url="https://www.nicb.org/vincheck",
            notes="גניבות/טוטאל-לוס — חינמי עם הרשמה, אין API ציבורי.",
            status="deeplink",
        ),
        SourceLink(
            id="carfax",
            name="Carfax / AutoCheck",
            category="report",
            url="https://www.carfax.com/",
            notes="היסטוריית תאונות ארה״ב לפי VIN. בתשלום.",
            status="paid",
        ),
        SourceLink(
            id="nhtsa_complaints_web",
            name="NHTSA complaints",
            category="forum",
            url="https://www.nhtsa.gov/recalls",
            official=True,
            status="deeplink",
        ),
    ]


def eu_links(plate: str, country: str) -> list[SourceLink]:
    from .europe import EU_DEEPLINKS

    return [
        SourceLink(
            id="eu_gov",
            name=f"פורטל רישוי {country}",
            category="official",
            url=EU_DEEPLINKS.get(country, "https://europa.eu/"),
            official=True,
            status="deeplink",
        ),
        SourceLink(
            id="mobile_de",
            name="Mobile.de",
            category="market",
            url="https://www.mobile.de/",
            status="deeplink",
        ),
        SourceLink(
            id="autoscout",
            name="AutoScout24",
            category="market",
            url="https://www.autoscout24.com/",
            status="deeplink",
        ),
    ]
