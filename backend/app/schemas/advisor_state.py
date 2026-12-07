"""Validated, versioned turn-boundary state and complete result snapshots."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.rag import FollowupDecision
from app.schemas.search import SearchIntent, StrictModel


class ProductReference(StrictModel):
    product_id: int = Field(gt=0, strict=True)
    name: str = Field(min_length=1, max_length=240)
    slug: str = Field(min_length=1, max_length=240)


class SavedProduct(BaseModel):
    # Keep all established catalog-card fields, validating identity and scores.
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    product_id: int = Field(gt=0, strict=True)
    name: str = Field(min_length=1, max_length=240)
    slug: str = Field(min_length=1, max_length=240)
    match_score: float | None = Field(default=None, ge=0, le=100)
    ranking_score: float | None = Field(default=None, ge=0, le=100)
    evidence_hash: str | None = Field(default=None, max_length=64)


class SavedResult(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    items: list[SavedProduct] = Field(default_factory=list, max_length=9)


class PendingChange(StrictModel):
    incoming: SearchIntent
    base: SearchIntent | None = None


class PendingFollowup(StrictModel):
    kind: Literal["answer", "compare", "similar"] = "answer"
    scope: Literal["current", "previous"] = "current"
    attributes: list[str] = Field(default_factory=list, max_length=6)
    question: str | None = Field(default=None, max_length=400)


class AdvisorState(StrictModel):
    schema_version: Literal[3] = 3
    phase: Literal["collecting", "clarifying", "conflict", "review", "results"]
    intent: SearchIntent
    result: SavedResult | None = None
    previous_result: SavedResult | None = None
    current_products: list[ProductReference] = Field(default_factory=list, max_length=9)
    previous_products: list[ProductReference] = Field(default_factory=list, max_length=9)
    result_requirements: SearchIntent | None = None
    previous_requirements: SearchIntent | None = None
    result_at: str | None = None
    previous_result_at: str | None = None
    result_version: int = Field(default=0, ge=0)
    previous_result_version: int = Field(default=0, ge=0)
    explanation_job_id: str | None = Field(default=None, max_length=36)
    rag_response: dict[str, Any] | None = None
    question: dict[str, Any] | None = None
    conflicts: list[dict[str, Any]] = Field(default_factory=list, max_length=12)
    pending: PendingChange | None = None
    pending_followup: PendingFollowup | None = None
    followup: FollowupDecision | None = None
    comparison_targets: list[int] = Field(default_factory=list, max_length=9)
    purchase_requirements: list[dict[str, Any]] = Field(default_factory=list, max_length=4)
    similarity_anchor: int | None = Field(default=None, gt=0)
    current_user_message: str = Field(default="", max_length=400)
    preference_answered: bool = False
    guided: bool = False
    clarification_count: int = Field(default=0, ge=0, le=3)
    turns: int = Field(default=0, ge=0, le=24)
    messages: list[dict[str, str]] = Field(max_length=32)

    @model_validator(mode="after")
    def coherent_results(self):
        for result, products in [
            (self.result, self.current_products),
            (self.previous_result, self.previous_products),
        ]:
            if len({p.product_id for p in products}) != len(products):
                raise ValueError("Duplicate snapshot references")
            if result is not None and len({p.product_id for p in result.items}) != len(result.items):
                raise ValueError("Duplicate snapshot products")
            if result is not None and products:
                if [p.product_id for p in products] != [p.product_id for p in result.items]:
                    raise ValueError("References must preserve their own result snapshot order")
        return self


def validated_state(raw):
    values = dict(raw)
    version = values.get("schema_version", 1)
    if type(version) is not int or version not in {1, 2, 3}:
        raise ValueError("Unsupported conversation state version")
    values["schema_version"] = 3
    if values.get("result_requirements") is None and values.get("result"):
        values["result_requirements"] = values["intent"]
    # Preserve nullable legacy keys while avoiding uninitialised optional aliases.
    return AdvisorState.model_validate(values).model_dump(mode="json", exclude_unset=True)
