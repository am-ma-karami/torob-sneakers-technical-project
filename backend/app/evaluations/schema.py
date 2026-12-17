from typing import Any, Literal
from uuid import UUID

from pydantic import Field, StrictBool, model_validator

from app.schemas.search import StrictModel

EVALUATOR_VERSION = "rad-evaluator-v6.10-result-integrity"
SCORE_VERSION = "task-family-exact-v3"


class Criterion(StrictModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]{1,80}$")
    description: str = Field(min_length=10, max_length=400)
    expected: StrictBool


class Rubric(StrictModel):
    method: Literal["deterministic"]
    version: Literal["rad-rubric-v2"]
    criteria: list[Criterion] = Field(min_length=1, max_length=30)


class EvalCase(StrictModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,79}$")
    family: str = Field(min_length=1, max_length=100)
    split: Literal["development", "regression", "holdout"]
    task: Literal[
        "intent",
        "intent_guard",
        "merge",
        "reference",
        "route",
        "grounding_guard",
        "grounding",
        "retrieval",
        "conversation",
        "fault",
        "pipeline",
        "source",
        "guidance",
        "price_context",
        "quality_evidence",
        "quality_hypothesis",
    ]
    title: str = Field(min_length=1, max_length=200)
    tags: list[str] = Field(min_length=1, max_length=12)
    severity: Literal["critical", "quality"] = "quality"
    source: Literal["synthetic", "audit_regression"] = "synthetic"
    review_status: Literal["needs_human_review"] = "needs_human_review"
    smoke: bool = False
    input: dict[str, Any]
    expected: dict[str, Any]
    max_calls: int = Field(default=0, ge=0, le=4)
    rubric: Rubric
    reference: dict[str, Any] | None = None

    @model_validator(mode="after")
    def live_targets(self):
        from app.evaluations.contracts import criterion_keys, validate_expected

        validate_expected(self.task, self.expected, self.input)
        declared = [c.id for c in self.rubric.criteria]
        required = criterion_keys(self.task, self.input, self.expected)
        if declared != required or not all(c.expected for c in self.rubric.criteria):
            raise ValueError("Rubric must declare every implemented criterion exactly once")
        live = self.task in {"intent", "route", "grounding", "conversation", "pipeline", "quality_hypothesis"}
        if self.task == "grounding" and self.input.get("execution") == "production":
            if self.expected["response_type"] not in {"answer", "compare", "why_not"}:
                raise ValueError("Free production grounding cases must use deterministic answer paths")
            live = False
        if self.task == "quality_hypothesis" and self.input.get("execution") == "deterministic":
            live = False
        if live != (self.max_calls > 0):
            raise ValueError("Only model targets declare paid call bounds")
        return self


class EvalSuite(StrictModel):
    version: str
    name: str
    description: str
    cases: list[EvalCase] = Field(min_length=30, max_length=500)

    @model_validator(mode="after")
    def integrity(self):
        if len({c.id for c in self.cases}) != len(self.cases):
            raise ValueError("Duplicate case ID")
        groups: dict[str, str] = {}
        for case in self.cases:
            if case.family in groups and groups[case.family] != case.split:
                raise ValueError("Semantic family leaked across splits")
            groups[case.family] = case.split
        return self


class RunInput(StrictModel):
    mode: Literal["contract", "live"] = "contract"
    profile: Literal["smoke", "regression", "holdout", "all"] = "smoke"
    repetitions: int = Field(default=1, ge=1, le=3, strict=True)
    max_calls: int = Field(default=0, ge=0, le=160, strict=True)
    target: Literal["all", "intent", "retrieval", "conversation", "rag", "pipeline"] = "all"
    baseline_id: UUID | None = None
    case_ids: list[str] | None = Field(default=None, min_length=1, max_length=150)

    @model_validator(mode="after")
    def bounds(self):
        if self.case_ids is not None and len(set(self.case_ids)) != len(self.case_ids):
            raise ValueError("Duplicate selected case IDs")
        if self.mode == "contract" and self.max_calls:
            raise ValueError("Contract evaluation cannot spend API calls")
        if self.mode == "live" and not self.max_calls:
            raise ValueError("Live evaluation requires an explicit positive call budget")
        return self


class AnnotationInput(StrictModel):
    top3_relevant: bool | None = None
    buyable: bool | None = None
    within_three_questions: bool | None = None
    verdict: Literal["accept", "reject", "needs_review"]
    relevance: int = Field(ge=1, le=5)
    faithfulness: int = Field(ge=1, le=5)
    helpfulness: int = Field(ge=1, le=5)
    note: str = Field(default="", max_length=1000)
