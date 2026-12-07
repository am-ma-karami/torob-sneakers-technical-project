"""Citation-first LangChain generation with deterministic, fail-closed validation."""

import json
import logging
from contextlib import nullcontext
from time import monotonic

from app.core.ai_errors import EvidenceValidationError
from app.core.observability import event, timed
from app.schemas.rag import GroundedDraft
from app.schemas.search import HardFilters
from app.services.ai_prompts import GROUND
from app.services.llm import structured
from app.services.rag_context import build, retrieve

logger = logging.getLogger(__name__)


@timed("grounded_generation")
def generate(context):
    return structured(GroundedDraft, GROUND, context)


@timed("response_validation")
def validate(context, draft, session):
    draft = GroundedDraft.model_validate(draft.model_dump() if hasattr(draft, "model_dump") else draft)
    if draft.response_type != context["response_type"]:
        raise EvidenceValidationError("RESPONSE_TYPE_CHANGED")
    seen, ordered = set(), []
    for claim in draft.claims:
        fact = context["facts"].get(claim.evidence_id)
        if not fact or claim.evidence_id in seen:
            raise EvidenceValidationError("INVALID_EVIDENCE_REFERENCE")
        for field in ("product_ids", "field", "value", "unit"):
            if json.dumps(getattr(claim, field), sort_keys=True, allow_nan=False) != json.dumps(
                fact[field], sort_keys=True, allow_nan=False
            ):
                # JSON distinguishes booleans/strings from numerical facts.
                # Normalise only equivalent finite numerical representations.
                a, b = getattr(claim, field), fact[field]
                if field != "value" or type(a) not in (int, float) or type(b) not in (int, float) or a != b:
                    raise EvidenceValidationError({"unit": "INVALID_UNIT", "value": "UNSUPPORTED_MEASUREMENT", "product_ids": "INVALID_PRODUCT_REFERENCE", "field": "UNSUPPORTED_MEASUREMENT"}[field])
        if claim.text not in fact["wordings"]:
            raise EvidenceValidationError("UNSUPPORTED_WORDING")
        seen.add(claim.evidence_id)
        if len(claim.product_ids) == 1:
            for sid in claim.product_ids:
                if sid not in ordered:
                    ordered.append(sid)
    if not set(context["required_fact_ids"]) <= seen:
        raise EvidenceValidationError("MISSING_REQUIRED_LIMITATION")
    if context["response_type"] == "recommendation" and ordered != context["ranked_ids"]:
        raise EvidenceValidationError("RANKING_MODIFICATION")
    if any(s not in context["suggested_followups"] for s in draft.suggested_followups):
        raise EvidenceValidationError("UNSUPPORTED_FOLLOWUP")
    # Re-read actual source facts after the model call, rather than trusting stale context.
    validate_sources(context, session)
    return draft


def validate_sources(context, session):
    hard = HardFilters.model_validate(context["confirmed_requirements"].get("hard_filters", {}))
    current = retrieve(
        session,
        [p["product_id"] for p in context["products"]],
        hard,
        allow_ineligible=context["response_type"] == "why_not",
    )
    if any(
        p["product_id"] not in current["allowed"]
        or p["product_id"] not in current["docs"]
        or current["docs"][p["product_id"]].content_hash != p["content_hash"]
        for p in context["products"]
    ):
        raise EvidenceValidationError("STALE_EVIDENCE", "source_changed_during_generation")
    if context.get("commerce_source_hashes"):
        from app.services.dataset_quality import store_summaries
        latest = store_summaries(session, [int(sid) for sid in context["commerce_source_hashes"]])
        if any(latest[int(sid)]["evidence_hash"] != digest for sid, digest in context["commerce_source_hashes"].items()):
            raise EvidenceValidationError("STALE_EVIDENCE", "commerce_source_changed")


def fallback(context):
    chosen = []
    if context["response_type"] == "recommendation":
        for sid in context["ranked_ids"]:
            options = [f for f in context["facts"].values() if f["product_ids"] == [sid]]
            preferred = next(
                (f for f in options if f["field"] == "preference_breakdown"), options[0] if options else None
            )
            if preferred:
                chosen.append(preferred)
    else:
        comparisons = [f for key, f in context["facts"].items() if key.startswith("compare:")]
        # Context is already bounded to 9 products and 6 attributes. Truncating to
        # eight facts silently dropped measurements for the last selected shoe.
        chosen = comparisons + [f for f in context["facts"].values() if len(f["product_ids"]) == 1]
    chosen += [context["facts"][key] for key in context["required_fact_ids"] if key in context["facts"]]
    unique = {f["evidence_id"]: f for f in chosen}
    return dict(
        response_type=context["response_type"],
        claims=[
            dict(
                evidence_id=f["evidence_id"],
                product_ids=f["product_ids"],
                field=f["field"],
                value=f["value"],
                unit=f["unit"],
                text=f["wordings"][0],
            )
            for f in unique.values()
        ],
        suggested_followups=context["suggested_followups"],
    )


def public(context, draft, source, reason=None):
    event("rag_outcome", fallback=bool(reason), status="llm" if source == "llm" else "deterministic")
    payload = draft.model_dump() if hasattr(draft, "model_dump") else draft
    return dict(
        **payload,
        answer="\n".join(c["text"] for c in payload["claims"]) or "اطلاعات معتبر کافی برای پاسخ نداریم.",
        products=[{k: v for k, v in p.items() if k != "content_hash"} for p in context["products"]],
        referenced_product_ids=list(dict.fromkeys(s for c in payload["claims"] for s in c["product_ids"])),
        missing_information=[f["evidence_id"] for f in context["facts"].values() if f["value"] is None],
        generation_source=source,
        validation_status="validated" if source == "llm" else "deterministic_fallback" if reason else "deterministic_verified",
        fallback_reason=reason,
    )


def _answer(
    session, *, identifiers, kind, message, requirements, result=None, attributes=None, extra_facts=None
):
    started = monotonic()
    hard = HardFilters.model_validate(requirements.get("hard_filters", {}))
    data = retrieve(session, identifiers, hard, allow_ineligible=kind == "why_not")
    if "stores" in (attributes or []):
        from app.services.dataset_quality import store_summaries
        data["commerce"] = store_summaries(session, data["allowed"])
    invalidated = []
    if kind == "recommendation":
        rows = {x["product_id"]: x for x in (result or {}).get("items", [])}
        for sid in list(dict.fromkeys(identifiers))[:9]:
            expected = rows.get(sid, {}).get("evidence_hash")
            if (
                sid not in data["allowed"]
                or sid not in data["docs"]
                or (expected and expected != data["docs"][sid].content_hash)
            ):
                invalidated.append(sid)
        data["allowed"] = [i for i in data["allowed"] if i not in invalidated]
    context = build(
        data,
        kind=kind,
        message=message,
        requirements=requirements,
        result=result,
        attributes=attributes,
        extra_facts=extra_facts,
    )
    if not context["facts"]:
        output = public(context, fallback(context), "deterministic", "no_current_evidence")
        output["invalidated_product_ids"] = invalidated
        return output
    if kind in {"answer", "compare", "why_not"}:
        # These answers are already fully determined by verified measurements and rules.
        return public(context, fallback(context), "deterministic")
    try:
        draft = validate(context, generate(context), session)
        output = public(context, draft, "llm")
    except Exception as error:
        event("rag_fallback", fallback=True, error_category=getattr(error, "code", type(error).__name__))
        # Source changes trigger a fresh, deterministic context. No repeated paid call.
        try:
            validate_sources(context, session)
            changed = False
        except ValueError:
            changed = True
        if changed:
            data = retrieve(session, identifiers, hard, allow_ineligible=kind == "why_not")
            stale = [
                p["product_id"]
                for p in context["products"]
                if p["product_id"] not in data["allowed"]
                or p["product_id"] not in data["docs"]
                or data["docs"][p["product_id"]].content_hash != p["content_hash"]
            ]
            if kind == "recommendation":
                data["allowed"] = [i for i in data["allowed"] if i not in stale]
            context = build(
                data,
                kind=kind,
                message=message,
                requirements=requirements,
                result=None,
                attributes=attributes,
            )
        output = public(context, fallback(context), "deterministic", type(error).__name__)
        if changed:
            invalidated.extend(stale)
    if invalidated:
        output["invalidated_product_ids"] = list(dict.fromkeys(invalidated))
    logger.info(
        "rag kind=%s products=%d facts=%d source=%s elapsed_ms=%d",
        kind,
        len(context["products"]),
        len(context["facts"]),
        output["generation_source"],
        (monotonic() - started) * 1000,
    )
    return output


@timed("rag_answer")
def answer(session, **parameters):
    """Explanation failures must never discard already validated search cards."""
    try:
        # A failed evidence SQL query must not poison the caller's transaction.
        from app.services.ai_runtime import in_request
        with session.begin_nested() if session is not None and not in_request(session) else nullcontext():
            return _answer(session, **parameters)
    except Exception as error:
        from app.services.ai_runtime import in_request
        if session is not None and in_request(session):
            session.rollback()
        event("rag_unavailable", fallback=True, error_category="CONTEXT_UNAVAILABLE")
        event("rag_outcome", fallback=True, status="unavailable")
        logger.warning("rag unavailable stage=evidence_or_context type=%s", type(error).__name__)
        rows = (parameters.get("result") or {}).get("items", [])[:9]
        products = [dict(product_id=x["product_id"], name=x["name"], slug=x["slug"]) for x in rows]
        return dict(
            response_type=parameters["kind"],
            answer="نتیجه‌های جست‌وجو حفظ شدند، اما اطلاعات مستند کافی برای توضیح تازه در دسترس نیست. دوباره تلاش کن.",
            claims=[],
            products=products,
            referenced_product_ids=[],
            missing_information=["evidence_unavailable"],
            suggested_followups=[],
            generation_source="deterministic",
            validation_status="unavailable",
            fallback_reason=type(error).__name__,
        )
