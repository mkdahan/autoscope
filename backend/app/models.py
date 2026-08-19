from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


Country = Literal["IL", "US", "EU", "CN", "AUTO"]
EuCountry = Literal[
    "NL", "GB", "DE", "FR", "IT", "ES", "PL", "SE", "NO", "FI", "BE", "AT", "IE", "PT", "CZ"
]


class LookupRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=32)
    country: Country = "AUTO"
    eu_country: EuCountry | None = None
    language: Literal["he", "en", "zh"] = "he"


class LlmSettings(BaseModel):
    provider: str
    api_key: str = ""
    model: str | None = None
    base_url: str | None = None


class ChatRequest(BaseModel):
    query: str
    country: Country = "AUTO"
    eu_country: EuCountry | None = None
    language: Literal["he", "en", "zh"] = "he"
    message: str
    history: list[dict[str, str]] = Field(default_factory=list)
    settings: LlmSettings


class SourceLink(BaseModel):
    id: str
    name: str
    category: str
    url: str
    official: bool = False
    notes: str = ""
    status: Literal["live", "deeplink", "unavailable", "paid"] = "deeplink"


class DatasetHit(BaseModel):
    dataset: str
    label: str
    records: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None


class GuideLink(BaseModel):
    name: str
    url: str


class FieldGuide(BaseModel):
    title: str
    body: str
    links: list[GuideLink] = Field(default_factory=list)


class BuyerField(BaseModel):
    key: str
    label: str
    value: str | None = None
    found: bool = False
    group: Literal["key", "dry"] = "key"
    guide: FieldGuide | None = None


class MagazineCard(BaseModel):
    title: str
    summary: str = ""
    known_issues: list[str] = Field(default_factory=list)
    url: str
    year_url: str | None = None
    source: str = "auto.co.il"
    fetched: bool = False


class SimilarCar(BaseModel):
    make: str
    model: str
    year: int | None = None
    fuel: str | None = None
    color: str | None = None
    category: str | None = None
    magazine_url: str | None = None


class VehicleImage(BaseModel):
    url: str
    source: str
    credit: str = ""
    matched_color: bool = False


class BuyerSummary(BaseModel):
    headline: str
    blurb: str = ""
    found: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    risk_score: int = 0
    risk_label: str = ""
    test_days: int | None = None
    magazine: MagazineCard | None = None
    forum_url: str | None = None
    forum_name: str = "קארספורום"
    ideas: list[str] = Field(default_factory=list)
    price_story: str = ""
    insurance_story: str = ""
    price_title: str = ""
    yad2_url: str | None = None
    mot_price_url: str | None = None
    insurance_url: str | None = None
    levi_site_url: str | None = None
    levi_play_url: str | None = None
    levi_ios_url: str | None = None


class MarketEstimate(BaseModel):
    importer_new: int | None = None
    used_low: int | None = None
    used_high: int | None = None
    license_fee: int | None = None
    hova_low: int | None = None
    hova_high: int | None = None
    makif_low: int | None = None
    makif_high: int | None = None
    price_story: str = ""
    insurance_story: str = ""
    price_title: str = ""
    yad2_url: str | None = None
    mot_price_url: str | None = None
    insurance_url: str | None = None
    levi_site_url: str | None = None
    levi_play_url: str | None = None
    levi_ios_url: str | None = None


class VehicleReport(BaseModel):
    query: str
    normalized: str
    query_type: Literal["plate", "vin", "unknown"]
    country: str
    vehicle: dict[str, Any] | None = None
    registry_source: str | None = None
    datasets: list[DatasetHit] = Field(default_factory=list)
    sources: list[SourceLink] = Field(default_factory=list)
    flags: list[dict[str, str]] = Field(default_factory=list)
    stats: dict[str, Any] = Field(default_factory=dict)
    prompt: str = ""
    limitations: list[str] = Field(default_factory=list)
    fetched_at: str
    buyer_fields: list[BuyerField] = Field(default_factory=list)
    buyer_summary: BuyerSummary | None = None
    similar_cars: list[SimilarCar] = Field(default_factory=list)
    image: VehicleImage | None = None
    version: str = "1.1.0"
