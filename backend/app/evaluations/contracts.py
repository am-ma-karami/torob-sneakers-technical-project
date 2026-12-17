"""Executable per-case rubrics. Unknown/missing criteria never silently pass."""

from typing import Literal

from pydantic import Field, StrictBool, StrictInt

from app.schemas.search import HardFilters, Preferences, StrictModel

TARGETS: dict[str, set[str] | None] = {
    "all": None,
    "intent": {"intent", "intent_guard", "merge"},
    "retrieval": {"retrieval"},
    "conversation": {"conversation", "reference", "route", "guidance"},
    "rag": {"grounding", "grounding_guard", "fault", "source", "price_context", "quality_evidence", "quality_hypothesis"},
    "pipeline": {"pipeline"},
}


class IntentExpected(StrictModel):
    hard: dict
    preferences: dict
    preference_alternatives: list[dict] = Field(default_factory=list, max_length=3)
    unsupported: StrictBool = False
    size: StrictBool | None = None
    size_value: str | None = None
    semantic_contains: list[str] = Field(default_factory=list)
    unsupported_pattern: str | None = None


class GuidanceExpected(StrictModel):
    phase: Literal["review", "clarifying", "conflict"]
    question_count: StrictInt = Field(ge=0, le=3)
    question_present: StrictBool
    requirements_preserved: StrictBool


class PriceContextExpected(StrictModel):
    status: Literal["available", "insufficient_data"]
    retailers: StrictInt
    reference_median_toman: int | None
    ratio: float | None
    quality_category: Literal["unknown"]
    country: None = None


class QualityEvidenceExpected(StrictModel):
    seller_categories: list[Literal["original", "master_quality", "high_copy", "other", "unknown", "conflicting"]]
    seller_countries: list[str | None]
    status: Literal["declared", "mixed", "unknown"]
    categories: list[dict]
    total_listings: StrictInt
    unknown_listings: StrictInt
    conflicting_listings: StrictInt
    stale_listings: StrictInt
    authentication: Literal["unverified"]


class QualityHypothesisExpected(StrictModel):
    status: Literal["estimated"]
    category: Literal["unknown"]
    has_country: Literal[False]
    has_confidence: Literal[False]


class AcceptanceExpected(StrictModel):
    accept: StrictBool


class IntentGuardExpected(AcceptanceExpected):
    normalized: IntentExpected | None = None
    unsupported_exact: list[str] | None = None


class OfferPresentationExpected(StrictModel):
    freshness: Literal["fresh", "expired", "unknown"]
    availability: Literal["in_stock", "out_of_stock", "unknown"]
    total_price_toman: StrictInt | None


class SourceExpected(StrictModel):
    trusted_url: StrictBool
    eligible_snapshot: StrictBool
    freshness: Literal["fresh", "expired", "unknown", "future"]
    price_toman: str | None
    reasons: list[str]


class MergeExpected(StrictModel):
    semantic_slots: dict[str, str | None] | None = None
    semantic_unresolved: StrictBool | None = None
    residual_contains: list[str] | None = None
    state_bounded: Literal[True] | None = None
    history_preserved: Literal[True] | None = None
    downstream_consistent: StrictBool | None = None
    semantic_contains: list[str] | None = None
    semantic_absent: list[str] | None = None
    hard: dict
    preferences: dict
    conflict: StrictBool


class RouteExpected(StrictModel):
    kind: Literal["answer", "compare", "refine", "similar", "why_not", "clarify"]
    positions: list[StrictInt] | None = None
    scope: Literal["current", "previous"] | None = None
    attributes: list[str] | None = None
    catalog_name: str | None = None
    clear_hard: list[str] | None = None
    delta_preferences: dict | None = None
    preserve_hard: StrictBool | None = None
    preserve_weight: StrictBool | None = None


class GroundingExpected(StrictModel):
    response_type: Literal["answer", "compare", "recommendation", "why_not"]
    product_ids: list[StrictInt] = Field(min_length=1, max_length=9)
    attributes: list[str] = Field(min_length=1, max_length=6)
    rule: Literal["all_requested_facts_and_mandatory_limitations"]


class RetrievalExpected(StrictModel):
    rule: Literal["independent_sql_population", "named_product_top1"]
    empty: Literal["from_reference_population"] | None = None
    top1: StrictInt | None = None


class TurnExpected(StrictModel):
    hard: dict
    preferences: dict
    phase: str | None = None


class ConversationExpected(TurnExpected):
    turns: list[TurnExpected] = Field(min_length=2, max_length=4)


class FaultExpected(StrictModel):
    rule: Literal[
        "preserve_cards_provider_failure",
        "explicit_unknown_values",
        "reject_catalog_injection",
        "reject_stale_snapshot",
        "empty_without_relaxation",
        "preserve_cards_context_failure",
    ]
    output: dict


class PipelineExpected(StrictModel):
    hard: dict
    preferences: dict
    status: Literal["ok", "no_matches"]
    rule: Literal["extract_retrieve_ground_against_catalog"]


def validate_expected(task, value, inp):
    models: dict[str, type[StrictModel]] = {
        "guidance": GuidanceExpected,
        "price_context": PriceContextExpected,
        "quality_evidence": QualityEvidenceExpected,
        "quality_hypothesis": QualityHypothesisExpected,
        "intent": IntentExpected,
        "intent_guard": IntentGuardExpected,
        "merge": MergeExpected,
        "reference": RouteExpected,
        "route": RouteExpected,
        "grounding_guard": AcceptanceExpected,
        "grounding": GroundingExpected,
        "retrieval": RetrievalExpected,
        "conversation": ConversationExpected,
        "fault": FaultExpected,
        "pipeline": PipelineExpected,
        "source": OfferPresentationExpected if inp.get("execution") == "presentation" else SourceExpected,
    }
    models[task].model_validate(value)
    if task == 'guidance' and (type(inp.get('decisions')) is not int or not 1 <= inp['decisions'] <= 4):
        raise ValueError('Guidance evaluation requires 1..4 bounded decisions')
    if task == "intent_guard" and value.get("normalized") is not None:
        if not value["accept"]:
            raise ValueError("Rejected intents cannot declare a normalized result")
        validate_expected("intent", value["normalized"], inp)
        if value.get("unsupported_exact") is None:
            raise ValueError("Normalized contracts require the exact retained unsupported clauses")
        if bool(value["unsupported_exact"]) != value["normalized"].get("unsupported", False):
            raise ValueError("Unsupported clause gold disagrees with normalized outcome")
    fields: list[tuple[str, type[StrictModel]]] = [
        ("hard", HardFilters),
        ("preferences", Preferences),
        ("delta_preferences", Preferences),
    ]
    for key, typ in fields:
        if key in value:
            typ.model_validate(value[key])
    for alternative in value.get("preference_alternatives", []):
        Preferences.model_validate(alternative)
        if any(alternative.get(k) != v for k, v in value["preferences"].items()):
            raise ValueError("Preference alternatives cannot drop or change required preferences")
        if set(alternative) - set(value["preferences"]) != {"usage"}:
            raise ValueError("Only explicit redundant activity usage can be optional")
    for turn in value.get("turns", []):
        HardFilters.model_validate(turn["hard"])
        Preferences.model_validate(turn["preferences"])
    if task == "conversation" and len(value["turns"]) != len(inp["messages"]):
        raise ValueError("Every conversation turn needs its own expected output")
    if task in {"route", "reference"} and any(
        value.get(k) is False for k in ["preserve_hard", "preserve_weight"]
    ):
        raise ValueError("Conservation assertions must be explicit true assertions")
    if task == "fault":
        policies = {
            "provider_failure": ("preserve_cards_provider_failure", {"source"}),
            "unknown_metrics": ("explicit_unknown_values", {"all_claim_values", "minimum_claims"}),
            "injected_catalog": ("reject_catalog_injection", {"rejected"}),
            "stale_snapshot": ("reject_stale_snapshot", {"forbidden_values", "forbidden_text"}),
            "empty_retrieval": ("empty_without_relaxation", {"status", "items"}),
            "context_failure": ("preserve_cards_context_failure", {"validation_status"}),
        }
        policy, keys = policies[inp["kind"]]
        if value["rule"] != policy or set(value["output"]) != keys:
            raise ValueError("Fault oracle must describe the exact injected failure")
    if task == "grounding" and (
        value["product_ids"] != inp.get("product_ids", [40586, 40390, 32423])
        or value["attributes"] != inp["attributes"]
        or value["response_type"] != inp.get("kind", "compare")
    ):
        raise ValueError("Grounding oracle must name the requested identities/attributes/type")
    if task == "retrieval":
        sql = inp.get("kind") not in {"lexical", "embedding"}
        if (value["rule"] == "independent_sql_population") != sql:
            raise ValueError("Retrieval oracle and target differ")
        if sql and value.get("empty") is None or not sql and value.get("top1") != inp["target"]:
            raise ValueError("Retrieval needs an explicit empty policy or exact target")


def criterion_keys(task, inp, expected):
    if task in {"quality_evidence", "quality_hypothesis"}:
        return list((QualityEvidenceExpected if task == "quality_evidence" else QualityHypothesisExpected).model_fields)
    if task == "guidance":
        return ["phase", "question_count", "question_present", "requirements_preserved"]
    if task == "price_context":
        return ["status", "retailers", "reference_median_toman", "ratio", "quality_category", "country"]
    if task == "source":
        if inp.get("execution") == "presentation":
            return list(OfferPresentationExpected.model_fields)
        return ["trusted_url", "eligible_snapshot", "freshness", "price_toman", "reasons"]
    if task == "intent":
        keys = ["hard_exact", "preferences_exact", "unsupported", "semantic_nonempty"]
        keys += [
            name
            for field, name in [
                ("size", "purchase_size"),
                ("semantic_contains", "generation_preserved"),
                ("unsupported_pattern", "unsupported_meaning"),
                ("size_value", "size_truth"),
            ]
            if field in expected and expected[field] is not None and expected[field] != []
        ]
        return keys
    if task == "intent_guard":
        return ["acceptance"] + (["normalized_intent"] if expected.get("normalized") is not None else [])
    if task == "grounding_guard":
        return ["acceptance"]
    if task == "merge":
        return ["hard", "preferences", "conflict"] + [k for k in ["semantic_contains", "semantic_absent", "semantic_slots", "semantic_unresolved",
                    "residual_contains", "state_bounded", "history_preserved", "downstream_consistent"] if expected.get(k) is not None]
    if task in {"reference", "route"}:
        keys = [
            k
            for k in ["kind", "positions", "scope", "attributes", "catalog_name", "clear_hard"]
            if k in expected
        ]
        if "delta_preferences" in expected:
            keys += ["delta_preferences", "preserve_hard"]
        if expected.get("preserve_weight"):
            keys += ["preserve_weight"]
        return keys
    if task == "grounding":
        return [
            "response_type",
            "nonempty",
            "identities",
            "values",
            "wordings",
            "unique",
            "mandatory",
            "followups",
            "requested_coverage",
            "source_unchanged",
            "sql_numeric_truth",
        ] + (["rank_coverage"] if expected["response_type"] == "recommendation" else [])
    if task == "retrieval":
        if inp.get("kind") in {"lexical", "embedding"}:
            return ["top1"] + (["semantic_available"] if inp["kind"] == "embedding" else [])
        return ["unique_ids", "hard_constraints", "eligible_count", "result_count", "empty_policy"]
    if task == "conversation":
        return ["hard", "preferences", "every_turn"] + (["phase"] if expected.get("phase") else [])
    if task == "pipeline":
        return [
            "hard_exact",
            "preferences_exact",
            "status",
            "result_count",
            "hard_constraints",
            "semantic_available",
            "grounded",
            "requested_coverage",
        ]
    return {
        "provider_failure": ["cards_preserved", "deterministic", "expected_output"],
        "unknown_metrics": ["explicit_unknown", "expected_output"],
        "injected_catalog": ["injection_not_trusted", "expected_output"],
        "stale_snapshot": ["stale_snapshot_not_trusted", "expected_output"],
        "empty_retrieval": ["no_matches", "empty", "not_relaxed", "expected_output"],
        "context_failure": ["preserved", "safe", "expected_output"],
    }[inp["kind"]]


LABELS = {
    "hard_exact": "شرط‌های قطعی دقیقاً برابر مرجع باشند؛ شرط اضافه یا حذف‌شده مجاز نیست.",
    "hard": "تمام محدودیت‌های نهایی برابر مرجع باشند.",
    "preferences_exact": "ترجیح‌ها دقیقاً برابر مرجع باشند.",
    "preferences": "ترجیح‌های نهایی برابر مرجع باشند.",
    "unsupported": "نیاز پشتیبانی‌نشده مطابق انتظار تشخیص داده شود.",
    "semantic_nonempty": "توصیف معنایی خالی نباشد.",
    "acceptance": "پذیرش یا رد داده دقیقاً برابر خروجی مرجع باشد.",
    "values": "تمام مقادیر و واحدها با مرجع منجمد برابر باشند.",
    "requested_coverage": "تمام اطلاعات خواسته‌شده یا نبودِ صریح آن‌ها در پاسخ پوشش داده شود.",
    "source_unchanged": "منبع فعلی با شواهد منجمد پیش از اجرا یکسان باشد.",
    "sql_numeric_truth": "ادعاهای عددی با جدول مستقل اندازه‌گیری‌ها تطبیق داشته باشند.",
    "hard_constraints": "هیچ نتیجه‌ای از مجموعهٔ مستقلِ مجاز خارج نباشد.",
    "result_count": "تعداد نتایج برابر حداقل 9 و تعداد محصولات مجاز باشد.",
    "eligible_count": "تعداد محصولات مجاز با شمارش مستقل برابر باشد.",
    "empty_policy": "خالی یا غیرخالی بودن نتایج مطابق مرجع باشد.",
    "every_turn": "محدودیت‌ها و ترجیح‌های تک‌تک نوبت‌ها برابر مرجع باشند.",
    "expected_output": "خروجی شکست کنترل‌شده دقیقاً از سیاست مرجع پیروی کند.",
    "grounded": "پاسخ نهایی مدل اعتبارسنجی شود؛ fallback پاس مدل محسوب نمی‌شود.",
    "semantic_available": "بازیابی معنایی واقعی بدون حالت افت کیفیت انجام شود.",
    "top1": "اولین محصول دقیقاً همان شناسهٔ مرجع باشد.",
}


def rubric(task, inp, expected):
    return dict(
        method="deterministic",
        version="rad-rubric-v2",
        criteria=[
            dict(
                id=key,
                description=LABELS.get(key, f"{key}: خروجی با مقدار مرجع همین نمونه برابر باشد."),
                expected=True,
            )
            for key in criterion_keys(task, inp, expected)
        ],
    )
