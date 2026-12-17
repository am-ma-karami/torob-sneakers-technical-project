"""Listing-level seller evidence is distinct from an authenticity certificate."""
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

QualityCategory = Literal["original", "master_quality", "high_copy", "other", "unknown", "conflicting"]


class QualityCapture(BaseModel):
    model_config = ConfigDict(extra="forbid")
    shoe_id: int = Field(gt=0)
    offer_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_url: str = Field(min_length=10, max_length=8192)
    captured_at: AwareDatetime
    # Only product-specific title/attributes, never a whole storefront/footer.
    product_text: str = Field(min_length=1, max_length=12000)
    identity_reviewed: Literal[True]

    @model_validator(mode="after")
    def valid_time(self):
        if self.captured_at > datetime.now(timezone.utc) + timedelta(minutes=5):
            raise ValueError("capture_in_future")
        return self


class SellerQuality(BaseModel):
    category: QualityCategory = "unknown"
    basis: Literal["seller_product_statement", "not_stated"] = "not_stated"
    country: str | None = None
    evidence: list[str] = Field(default_factory=list)
    source_url: str | None = None
    captured_at: datetime | None = None
    stale: bool = False
    disclaimer: str = "گفتهٔ فروشنده است؛ تأیید مستقل اصالت نیست."
    authentication: Literal["unverified"] = "unverified"


class DeclaredCategory(BaseModel):
    category: Literal["original", "master_quality", "high_copy", "other"]
    listings: int = Field(ge=1)


class QualitySummary(BaseModel):
    price_signals: list[Literal['far_below_reference', 'above_reference_range', 'within_reference_range']] = Field(default_factory=list, max_length=3)
    status: Literal["declared", "mixed", "unknown"] = "unknown"
    basis: Literal["seller_product_statement"] = "seller_product_statement"
    scope: Literal["iran_listings"] = "iran_listings"
    authentication: Literal["unverified"] = "unverified"
    categories: list[DeclaredCategory] = Field(default_factory=list, max_length=4)
    total_listings: int = Field(default=0, ge=0)
    unknown_listings: int = Field(default=0, ge=0)
    conflicting_listings: int = Field(default=0, ge=0)
    stale_listings: int = Field(default=0, ge=0)
    disclaimer: str = "گفتهٔ فروشنده دربارهٔ همان درگاه است؛ اصالت مستقل و موجودی تأیید نشده‌اند."


class PriceEstimate(BaseModel):
    status: Literal["estimated", "insufficient_data", "unavailable", "seller_declared"]
    category: Literal["original", "master_quality", "high_copy", "unknown"] = "unknown"
    basis: Literal["observed_price_context_v1"] = "observed_price_context_v1"
    message: str
    # Server-owned facts only. No country or calibrated confidence invented by LLM.
    inputs: dict = Field(default_factory=dict)
    model: str | None = None


class PriceQualityHypothesis(BaseModel):
    category: Literal["possible_replica"] = "possible_replica"
    basis: Literal["observed_price_discrepancy_v1"] = "observed_price_discrepancy_v1"
    confidence: Literal["uncalibrated"] = "uncalibrated"
    authentication: Literal["unverified"] = "unverified"
    label: str = "احتمال نسخهٔ غیراصل"
    message: str = "برآورد احتمالی از اختلاف قیمت است؛ تخفیف یا تفاوت کالا هم ممکن است. مستر و های‌کپی از قیمت قابل تفکیک نیستند."


class PriceCalibration(BaseModel):
    status: Literal["uncalibrated"] = "uncalibrated"
    labeled_samples: Literal[0] = 0
    low_ratio: float = 0.5
    high_ratio: float = 1.5
    policy: Literal["price-discrepancy-engineering-v1"] = "price-discrepancy-engineering-v1"
    interpretation: str = "آستانهٔ مهندسی اختلاف قیمت؛ دقت تشخیص اصالت اندازه‌گیری نشده است."


class PriceComparison(BaseModel):
    calibration: PriceCalibration = Field(default_factory=PriceCalibration)
    quality_hypothesis: PriceQualityHypothesis | None = None
    status: Literal["available", "insufficient_data"]
    basis: Literal["observed-foreign-price-median-v1", "observed-foreign-price-median-v2"]
    quality_category: Literal["unknown"] = "unknown"
    country: None = None
    retailers: int = Field(ge=0)
    listing_price_toman: int | None = None
    reference_median_toman: int | None = None
    reference_min_toman: float | None = None
    reference_max_toman: float | None = None
    ratio: float | None = None
    signal: Literal["far_below_reference", "above_reference_range", "within_reference_range"] | None = None
    message: str
    caveat: str | None = None
    observed_at: str | None = None
    fx: list[dict] = Field(default_factory=list, max_length=16)
    comparison_scope: Literal["mapped_variant", "model_level_size_color_unverified"] = "model_level_size_color_unverified"
    references: list[dict] = Field(default_factory=list, max_length=64)
    references_truncated: bool = False


class SourceQuality(BaseModel):
    category: Literal["original", "unknown"] = "unknown"
    basis: Literal["official_brand", "store_authenticity_policy", "insufficient_evidence"] = "insufficient_evidence"
    authentication: Literal["unverified"] = "unverified"
    source_url: str | None = None
    listing_target: str | None = None
    reviewed_on: date | None = None
    message: str = "نوع کیفیت این درگاه تأیید نشده است."
