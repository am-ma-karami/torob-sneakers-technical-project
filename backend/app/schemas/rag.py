from typing import Any, Literal

from pydantic import Field, StrictInt

from app.schemas.search import SearchIntent, StrictModel


class FollowupDecision(StrictModel):
    kind: Literal["answer", "compare", "refine", "similar", "why_not", "clarify"]
    scope: Literal["current", "previous"] = "current"
    positions: list[StrictInt] = Field(default_factory=list, max_length=9)
    attributes: list[
        Literal[
            "weight",
            "drop",
            "foam",
            "width",
            "stack",
            "breathability",
            "durability",
            "flexibility",
            "materials",
            "pros",
            "cons",
            "score",
            "usage",
            "stability",
            "distance",
            "cushioning",
            "stores",
        ]
    ] = Field(default_factory=list, max_length=6)
    catalog_name: str = Field(default="", max_length=160)
    delta: SearchIntent = Field(default_factory=SearchIntent)
    clear_hard: list[Literal["brand", "category", "weight_min", "weight_max", "drop_min", "drop_max"]] = (
        Field(default_factory=list, max_length=6)
    )
    clear_preferences: list[
        Literal[
            "weight",
            "width",
            "cushion",
            "surface",
            "usage",
            "breathability",
            "durability",
            "flexibility",
            "cushioning",
        ]
    ] = Field(default_factory=list, max_length=9)
    clear_semantic: list[Literal["brand", "budget", "appearance"]] = Field(default_factory=list, max_length=3)
    clear_quote: str = Field(default="", max_length=400)
    clarification_kind: Literal['answer', 'compare', 'similar'] | None = None


class GroundedClaim(StrictModel):
    evidence_id: str = Field(max_length=120)
    product_ids: list[StrictInt] = Field(min_length=1, max_length=9)
    field: str = Field(max_length=100)
    value: Any = None
    unit: str | None = Field(default=None, max_length=40)
    text: str = Field(min_length=1, max_length=650)


class GroundedDraft(StrictModel):
    response_type: Literal["recommendation", "answer", "compare", "why_not"]
    claims: list[GroundedClaim] = Field(min_length=1, max_length=20)
    suggested_followups: list[str] = Field(default_factory=list, max_length=3)
