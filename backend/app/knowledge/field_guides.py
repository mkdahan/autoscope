from __future__ import annotations

from ..models import BuyerField, FieldGuide, GuideLink

LEVY = "https://levi-itzhak.co.il/"
YAD2 = "https://www.yad2.co.il/vehicles/cars"
CARZONE = "https://www.carzone.co.il/"
GOV_OWN = "https://www.gov.il/he/service/vehicle_ownership_transfer"
PLEDGE = "https://ica.justice.gov.il/SearchPledge/PledgeBrowse"
MOT_GARAGE = "https://data.gov.il/dataset/garage"
TEST = "https://www.gov.il/he/departments/topics/test"
NHTSA = "https://www.nhtsa.gov/recalls"
WOBI = "https://www.wobi.co.il/"
KONES = "https://konesy2.co.il/cars"


def _g(title: str, body: str, links: list[tuple[str, str]]) -> FieldGuide:
    return FieldGuide(
        title=title,
        body=body,
        links=[GuideLink(name=n, url=u) for n, u in links],
    )


GUIDES: dict[str, FieldGuide] = {
    "shnat_yitzur": _g(
        "שנת ייצור",
        "מופיעה ברישיון הרכב ובמאגר משרד התחבורה. אם חסרה — בדקו את הרישיון הפיזי או הזינו VIN ב־NHTSA.",
        [("מאגר רישוי", "https://data.gov.il/dataset/private-and-commercial-vehicles"), ("NHTSA VIN", "https://vpic.nhtsa.dot.gov/decoder/")],
    ),
    "kinuy_mishari": _g(
        "דגם",
        "כינוי מסחרי ממאגר הרישוי. אם חסר (רכבים ישנים/לא פעילים) חפשו לפי קוד דגם ברישיון או במגזין אוטו.",
        [("אוטו — קטלוג דגמים", "https://www.auto.co.il/cars/new-vehicles/")],
    ),
    "tozeret_nm": _g(
        "יצרן",
        "תוצרת משרד התחבורה. לפעמים מופיע עם ארץ (למשל שברולט ארה״ב).",
        [("מאגר רישוי", "https://data.gov.il/dataset/private-and-commercial-vehicles")],
    ),
    "tzeva_rechev": _g(
        "צבע",
        "הצבע הרשום ברישוי, לא בהכרח הצבע בפועל אחרי צביעה. השוו לרישיון ולתמונות המודעה.",
        [("יד2", YAD2)],
    ),
    "sug_delek_nm": _g(
        "סוג דלק",
        "בנזין / סולר / חשמל / היברידי ממאגר הרישוי. משפיע על אגרה, טסט וביטוח.",
        [("מאגר רישוי", "https://data.gov.il/dataset/private-and-commercial-vehicles")],
    ),
    "baalut": _g(
        "סוג בעלות נוכחי",
        "פרטי / החכר / השכרה / סוחר / חברה. אין שם חברת ליסינג במאגר הפתוח — דרשו מהמוכר.",
        [("העברת בעלות", GOV_OWN)],
    ),
    "owners": _g(
        "מספר ידיים / העברות",
        "אין «יד» כמו ביד2 במאגר הפתוח. יש היסטוריית סוג בעלות (תאריך+סוג). מספר בעלים מדויק אצל המוכר, ברישיון, או בדוח Carzone.",
        [("Carzone", CARZONE), ("העברת בעלות", GOV_OWN)],
    ),
    "km": _g(
        "קילומטראז׳",
        "אין מונה ק״מ חי לפי לוחית במאגר הפתוח. יש מאגר שינוי מבנה/ק״מ חלקי. הק״מ האמיתי: רישיון, תמונת לוח שעונים, טיפולים, דוח מסחרי.",
        [("Carzone", CARZONE), ("יד2 — שדה ק״מ במודעה", YAD2)],
    ),
    "tokef_dt": _g(
        "תוקף רישיון / טסט",
        "תאריך תוקף ממאגר הרישוי. אם חסר — ברישיון הפיזי או באתר משרד התחבורה אחרי הזדהות.",
        [("טסט", TEST)],
    ),
    "mivchan_acharon_dt": _g(
        "טסט אחרון",
        "תאריך מבחן הרישוי האחרון. פער גדול בין טסט אחרון לתוקף — שאלו למה.",
        [("טסט", TEST)],
    ),
    "misgeret": _g(
        "שילדה / VIN",
        "מספר שלדה ברישיון. חובה להתאים פיזית לשלדה. VIN אמריקאי נבדק ב־NHTSA.",
        [("NHTSA VIN decoder", "https://vpic.nhtsa.dot.gov/decoder/"), ("קריאות תיקון", NHTSA)],
    ),
    "ramat_gimur": _g(
        "רמת גימור",
        "לא תמיד במאגר. מופיע במודעות יד2, במחירון לוי יצחק, ובקטלוג אוטו לפי שנה.",
        [("אוטו", "https://www.auto.co.il/"), ("לוי יצחק", LEVY)],
    ),
    "gear": _g(
        "תיבת הילוכים",
        "אין שדה גיר אחיד במאגר הרישוי הפתוח. מופיע ביד2, במפרט יבואן, ובמגזין אוטו.",
        [("אוטו", "https://www.auto.co.il/"), ("יד2", YAD2)],
    ),
    "engine": _g(
        "מנוע",
        "קוד מנוע (degem_manoa) במאגר. נפח/כוח — במפרט WLTP, אוטו, או NHTSA.",
        [("אוטו", "https://www.auto.co.il/")],
    ),
    "kvutzat_zihum": _g(
        "קבוצת זיהום",
        "1 נקי — 15 מזהם. משפיע על אגרה שנתית ועל ערך מכירה.",
        [("מאגר רישוי", "https://data.gov.il/dataset/private-and-commercial-vehicles")],
    ),
    "accidents": _g(
        "היסטוריית תאונות",
        "אין מאגר תאונות ציבורי לפי לוחית בישראל. דרשו דוח שמאי, בדקו פח/צבע, ודוחות מסחריים (Carzone). הלמ״ס מפרסם רק סטטיסטיקה מצרפית.",
        [("Carzone", CARZONE), ("מוסכים מורשים", MOT_GARAGE)],
    ),
    "levy": _g(
        "מחירון לוי יצחק",
        "אין API ציבורי. פתחו את האפליקציה הרשמית והדביקו כאן ידנית. חלופה חלקית: מחירון יבואן ב־data.gov.il ומחירון העם של משרד התחבורה.",
        [("לוי יצחק", LEVY), ("מחירון העם", "https://carlistprice.mot.gov.il/")],
    ),
    "pledges": _g(
        "שעבוד / עיקול / כינוס",
        "רשם המשכונות לפי ת.ז. של המוכר (אגרה). עיקול מתגלה בהעברת בעלות. מודעות כינוס: כונס יד2 / konesy2.",
        [("רשם המשכונות", PLEDGE), ("כונס נכסים — רכב", KONES)],
    ),
    "stolen": _g(
        "גניבה / אובדן גמור",
        "לא במאגר הפתוח. חברת הביטוח / משטרה / דוח מסחרי. אל תסתפקו בהיעדר אזהרה כאן.",
        [("Carzone", CARZONE)],
    ),
    "insurance": _g(
        "עלות ביטוח",
        "אין פרמיית ביטוח במאגרי הממשלה. השוו באתרי השוואה לפי דגם, שנתון, עיר וגיל נהג.",
        [("וובי", WOBI)],
    ),
}


def field_guide(key: str) -> FieldGuide:
    return GUIDES.get(key) or _g(
        "איך להשיג את הנתון",
        "השדה לא הגיע מהמאגר הפתוח. בדקו רישיון, מודעת יד2, דוח Carzone, או מגזין אוטו לדגם.",
        [("יד2", YAD2), ("Carzone", CARZONE), ("אוטו", "https://www.auto.co.il/")],
    )


def as_text(v: object) -> str | None:
    if v is None or v == "":
        return None
    return str(v)
