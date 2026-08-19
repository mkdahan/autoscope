from __future__ import annotations

CKAN_URL = "https://data.gov.il/api/3/action/datastore_search"
NHTSA_VPIC = "https://vpic.nhtsa.dot.gov/api/vehicles"
NHTSA_API = "https://api.nhtsa.gov"
RDW_BASE = "https://opendata.rdw.nl/resource"
WAYBACK_CDX = "https://web.archive.org/cdx/search/cdx"

USER_AGENT = (
    "Autoscope/1.0 (vehicle open-data aggregator; +https://autoscope.local)"
)

HTTP_TIMEOUT = 18.0
CACHE_TTL_SECONDS = 6 * 60 * 60
DEVELOPER_EMAIL = "mkdahan@gmail.com"
APP_VERSION = "1.1.0"
GITHUB_REPO = "mkdahan/autoscope"


# Official Ministry of Transport datasets on data.gov.il
IL_RESOURCES = {
    "active_private": "053cea08-09bc-40ec-8f7a-156f0677aff3",
    "public_vehicles": "cf29862d-ca25-4691-84f6-1be60dcb4a1e",
    "personal_import": "03adc637-b6fe-402b-9937-7c3d3afc9140",
    "inactive_with_model": "f6efe89a-fb3d-43a4-bb61-9bf12a9b9099",
    "inactive_without_model": "6f6acd03-f351-4a8f-8ecf-df792f4f573a",
    "final_cancel": "851ecab1-0622-4dbe-a6c7-f950cf82abf9",
    "disabled_parking": "c8b9f9c8-4612-4068-934f-d4acd2e3c06e",
    "hagbalat_recall": "36bf1404-0be4-49d2-82dc-2f1ead4a8b93",
    "recall_catalog": "2c33523f-87aa-44ec-a736-edbb0a82975e",
    "wltp": "142afde2-6228-49f9-8a29-9b6c3a0cbe40",
    "mileage": "56063a99-8a3e-4ff4-912e-5966c0279bad",
    "ownership": "bb2355dc-9ec7-4f06-9c3f-3344672171da",
    "motorcycles": "0f16b39a-6016-408d-805d-31f40d5a0990",
    "heavy_no_model": "df773fd2-e598-4772-b6ec-d0b7e12f8762",
    "importer_prices": "39f455bf-6db0-4926-859d-017f34eacbcb",
    "garages": "bb68386a-a331-4bbc-b668-bba2766d517d",
}

FIELD_LABELS_HE = {
    "mispar_rechev": "מספר רישוי",
    "tozeret_nm": "יצרן / תוצרת",
    "kinuy_mishari": "כינוי מסחרי",
    "degem_nm": "קוד דגם",
    "degem_cd": "מזהה דגם",
    "tozeret_cd": "מזהה תוצרת",
    "ramat_gimur": "רמת גימור",
    "ramat_eivzur_betihuty": "רמת אבזור בטיחותי",
    "kvutzat_zihum": "קבוצת זיהום (1 נקי — 15 מזהם)",
    "shnat_yitzur": "שנת ייצור",
    "degem_manoa": "קוד מנוע",
    "mivchan_acharon_dt": "תאריך טסט אחרון",
    "tokef_dt": "תוקף רישיון",
    "baalut": "סוג בעלות",
    "misgeret": "מספר שילדה (VIN)",
    "tzeva_rechev": "צבע",
    "zmig_kidmi": "צמיג קדמי",
    "zmig_ahori": "צמיג אחורי",
    "sug_delek_nm": "סוג דלק",
    "horaat_rishum": "הוראת רישום",
    "moed_aliya_lakvish": "מועד עלייה לכביש",
    "sug_degem": "סוג דגם",
}

LLM_PROVIDERS = {
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "chat_path": "/chat/completions",
        "default_model": "gpt-4.1-mini",
        "auth": "bearer",
    },
    "anthropic": {
        "label": "Anthropic Claude",
        "base_url": "https://api.anthropic.com/v1",
        "chat_path": "/messages",
        "default_model": "claude-sonnet-4-5",
        "auth": "anthropic",
    },
    "google": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "chat_path": "/models/{model}:generateContent",
        "default_model": "gemini-2.5-flash",
        "auth": "google",
    },
    "groq": {
        "label": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "chat_path": "/chat/completions",
        "default_model": "llama-3.3-70b-versatile",
        "auth": "bearer",
    },
    "mistral": {
        "label": "Mistral",
        "base_url": "https://api.mistral.ai/v1",
        "chat_path": "/chat/completions",
        "default_model": "mistral-small-latest",
        "auth": "bearer",
    },
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "chat_path": "/chat/completions",
        "default_model": "openai/gpt-4.1-mini",
        "auth": "bearer",
    },
    "deepseek": {
        "label": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "chat_path": "/chat/completions",
        "default_model": "deepseek-chat",
        "auth": "bearer",
    },
    "ollama": {
        "label": "Ollama (מקומי)",
        "base_url": "http://127.0.0.1:11434/v1",
        "chat_path": "/chat/completions",
        "default_model": "llama3.1",
        "auth": "none",
    },
}
