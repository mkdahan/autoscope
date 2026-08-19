from __future__ import annotations

import re
from typing import Any

MAKE_SLUGS = {
    "שברולט": "chevrolet",
    "chevrolet": "chevrolet",
    "טויוטה": "toyota",
    "toyota": "toyota",
    "יונדאי": "hyundai",
    "hyundai": "hyundai",
    "קיה": "kia",
    "kia": "kia",
    "מאזדה": "mazda",
    "mazda": "mazda",
    "סקודה": "skoda",
    "skoda": "skoda",
    "פולקסווגן": "volkswagen",
    "volkswagen": "volkswagen",
    "vw": "volkswagen",
    "פיג'ו": "peugeot",
    "פיג׳ו": "peugeot",
    "peugeot": "peugeot",
    "רנו": "renault",
    "renault": "renault",
    "סיטרואן": "citroen",
    "citroen": "citroen",
    "אופל": "opel",
    "opel": "opel",
    "פורד": "ford",
    "ford": "ford",
    "הונדה": "honda",
    "honda": "honda",
    "ניסאן": "nissan",
    "nissan": "nissan",
    "מיצובישי": "mitsubishi",
    "mitsubishi": "mitsubishi",
    "סובארו": "subaru",
    "subaru": "subaru",
    "סוזוקי": "suzuki",
    "suzuki": "suzuki",
    "ב.מ.וו": "bmw",
    "במוו": "bmw",
    "bmw": "bmw",
    "מרצדס": "mercedes",
    "mercedes": "mercedes",
    "אודי": "audi",
    "audi": "audi",
    "וולוו": "volvo",
    "volvo": "volvo",
    "לקסוס": "lexus",
    "lexus": "lexus",
    "אינפיניטי": "infiniti",
    "infiniti": "infiniti",
    "ג'יפ": "jeep",
    "jeep": "jeep",
    "קרייזלר": "chrysler",
    "chrysler": "chrysler",
    "דודג'": "dodge",
    "dodge": "dodge",
    "קאדילק": "cadillac",
    "cadillac": "cadillac",
    "טסלה": "tesla",
    "tesla": "tesla",
    "ביואיק": "buick",
    "buick": "buick",
    "לינקולן": "lincoln",
    "lincoln": "lincoln",
    "סיאט": "seat",
    "seat": "seat",
    "קופרה": "cupra",
    "cupra": "cupra",
    "פיאט": "fiat",
    "fiat": "fiat",
    "אלפא": "alfa-romeo",
    "אלפא רומיאו": "alfa-romeo",
    "מיני": "mini",
    "mini": "mini",
    "לנד רובר": "land-rover",
    "land rover": "land-rover",
    "יגואר": "jaguar",
    "jaguar": "jaguar",
    "פורשה": "porsche",
    "porsche": "porsche",
    "ביואיק": "buick",
    "mg": "mg",
    "אם.ג'י.": "mg",
    "byd": "byd",
    "צ'רי": "chery",
    "ג'ילי": "geely",
    "גאק": "gac",
    "איוויז": "aiways",
    "לינק אנד קו": "lynkco",
    "lynk": "lynkco",
    "דאצ'יה": "dacia",
    "איסוזו": "isuzu",
    "מאזדה": "mazda",
}

MODEL_SLUGS = {
    "טראוורס": "traverse",
    "טראברס": "traverse",
    "traverse": "traverse",
    "קורולה": "corolla",
    "corolla": "corolla",
    "קאמרי": "camry",
    "יאריס": "yaris",
    "ראב 4": "rav4",
    "rav4": "rav4",
    "סנטה פה": "santa-fe",
    "טוסון": "tucson",
    "איוניק": "ioniq",
    "ספורטאז": "sportage",
    "סורנטו": "sorento",
    "פיקנטו": "picanto",
    "סיד": "ceed",
    "אוקטביה": "octavia",
    "סופרב": "superb",
    "קודאק": "kodiaq",
    "קארוק": "karoq",
    "גולף": "golf",
    "פאסאט": "passat",
    "טיגואן": "tiguan",
    "פולו": "polo",
    "פוקוס": "focus",
    "פיאסטה": "fiesta",
    "קוגה": "kuga",
    "קונקט": "connect",
    "סיוויק": "civic",
    "אקורד": "accord",
    "cr-v": "cr-v",
    "קשקאי": "qashqai",
    "ג'וק": "juke",
    "מיקרה": "micra",
    "אאוטלנדר": "outlander",
    "לנסר": "lancer",
    "אימפרזה": "impreza",
    "פורסטר": "forester",
    "sx4": "sx4",
    "ויטרה": "vitara",
    "סוויפט": "swift",
    "ספארק": "spark",
    "קרוז": "cruze",
    "מאליבו": "malibu",
    "אקווינוקס": "equinox",
    "טאהו": "tahoe",
    "סילברדו": "silverado",
    "אימפלה": "impala",
    "קפטיבה": "captiva",
    "אורלנדו": "orlando",
    "אסטרה": "astra",
    "קורסה": "corsa",
    "מוקה": "mokka",
    "אינסיגניה": "insignia",
    "308": "308",
    "208": "208",
    "3008": "3008",
    "5008": "5008",
    "קליאו": "clio",
    "מגאן": "megane",
    "קדו": "kadjar",
    "קפצ'ור": "captur",
    "קנגו": "kangoo",
    "ברלינגו": "berlingo",
    "c3": "c3",
    "c4": "c4",
    "c5": "c5",
    "ליאונה": "leon",
    "איביזה": "ibiza",
    "אטאוס": "ateca",
    "x1": "x1",
    "x3": "x3",
    "x5": "x5",
    "סדרה 3": "3-series",
    "סדרה 5": "5-series",
    "c-class": "c-class",
    "e-class": "e-class",
    "glc": "glc",
    "a3": "a3",
    "a4": "a4",
    "a6": "a6",
    "q3": "q3",
    "q5": "q5",
    "q7": "q7",
    "xc40": "xc40",
    "xc60": "xc60",
    "xc90": "xc90",
    "v40": "v40",
    "s60": "s60",
    "rx": "rx",
    "nx": "nx",
    "ux": "ux",
    "רנגלר": "wrangler",
    "גרנד צ'ירוקי": "grand-cherokee",
    "מצליף": "compass",
    "מודל 3": "model-3",
    "model 3": "model-3",
    "model y": "model-y",
    "ליף": "leaf",
    "זואי": "zoe",
}

COLOR_EN = {
    "שחור": "black",
    "לבן": "white",
    "כסף": "silver",
    "כסוף": "silver",
    "אפור": "gray",
    "אפור מטאלי": "gray",
    "אדום": "red",
    "כחול": "blue",
    "ירוק": "green",
    "חום": "brown",
    "בז": "beige",
    "זהב": "gold",
    "צהוב": "yellow",
    "כתום": "orange",
    "סגול": "purple",
    "בורדו": "burgundy",
    "שמפניה": "beige",
}


def _first_token(name: str) -> str:
    cleaned = re.sub(r"ארה[״\"']?ב|יפן|גרמניה|קוריאה|צרפת|איטליה|סין|אנגליה|שוודיה", "", name)
    cleaned = cleaned.replace("-", " ").strip()
    return cleaned.split()[0] if cleaned.split() else name


def make_slug(vehicle: dict[str, Any] | None) -> str | None:
    if not vehicle:
        return None
    raw = str(vehicle.get("tozeret_nm") or vehicle.get("Make") or "").strip()
    if not raw:
        return None
    low = raw.lower()
    if low in MAKE_SLUGS:
        return MAKE_SLUGS[low]
    token = _first_token(raw)
    return MAKE_SLUGS.get(token) or MAKE_SLUGS.get(token.lower())


def model_slug(vehicle: dict[str, Any] | None) -> str | None:
    if not vehicle:
        return None
    raw = str(vehicle.get("kinuy_mishari") or vehicle.get("Model") or "").strip()
    if not raw:
        return None
    low = raw.lower().strip()
    if low in MODEL_SLUGS:
        return MODEL_SLUGS[low]
    for he, slug in MODEL_SLUGS.items():
        if he in low:
            return slug
    latin = re.sub(r"[^a-z0-9]+", "-", low)
    latin = latin.strip("-")
    if re.search(r"[a-z]", latin) and 1 < len(latin) < 40:
        return latin
    return None


def english_names(vehicle: dict[str, Any] | None) -> tuple[str, str]:
    make = make_slug(vehicle) or str((vehicle or {}).get("Make") or (vehicle or {}).get("tozeret_nm") or "")
    model = model_slug(vehicle) or str((vehicle or {}).get("Model") or (vehicle or {}).get("kinuy_mishari") or "")
    return make.replace("-", " "), model.replace("-", " ")


def color_en(vehicle: dict[str, Any] | None) -> str | None:
    if not vehicle:
        return None
    raw = str(vehicle.get("tzeva_rechev") or "").strip()
    if not raw:
        return None
    if raw in COLOR_EN:
        return COLOR_EN[raw]
    for he, en in COLOR_EN.items():
        if he in raw:
            return en
    return None


def search_phrase(vehicle: dict[str, Any] | None, year: str = "") -> str:
    make_he = str((vehicle or {}).get("tozeret_nm") or "")
    model_he = str((vehicle or {}).get("kinuy_mishari") or "")
    en_make, en_model = english_names(vehicle)
    parts = [p for p in (make_he, model_he, en_make, en_model, year) if p]
    return " ".join(dict.fromkeys(parts))
