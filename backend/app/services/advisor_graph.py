"""Bounded graph: guided discovery searches directly; legacy flows retain confirmation."""

import re
from copy import deepcopy
from datetime import datetime, timezone
from typing import Callable, NotRequired, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from app.core.observability import timed
from app.core.taxonomy import normalize
from app.schemas.advisor_state import validated_state
from app.schemas.search import HardFilters, Preferences, SearchIntent, SearchRequest
from app.services.advisor_intent import extract_turn
from app.services.ai_runtime import AIQuotaExceeded
from app.services.search_query import merge_requirements

ACTIVITIES = [
    ("running-shoes", "دویدن"),
    ("walking-shoes", "پیاده‌روی"),
    ("hiking-shoes", "طبیعت‌گردی"),
    ("training-shoes", "باشگاه"),
    ("sneakers", "روزمره"),
]
PRIORITIES = [
    ("light", "وزن سبک‌تر"),
    ("wide", "فضای جلوی پای جادار"),
    ("soft", "فوم نرم‌تر"),
    ("none", "ترجیح خاصی ندارم"),
]


class InvalidTurn(ValueError):
    pass


class FlowState(TypedDict):
    conversation: dict
    request: dict
    incoming: dict
    selection: str
    recommendation_pending: NotRequired[bool]
    finished: NotRequired[bool]


def initial_state(*, guided=False):
    return dict(
        schema_version=3,
        phase="collecting",
        intent=SearchIntent().model_dump(),
        result=None,
        current_products=[],
        previous_products=[],
        rag_response=None,
        purchase_requirements=[],
        question=None,
        conflicts=[],
        pending=None,
        preference_answered=False,
        turns=0,
        guided=guided,
        clarification_count=0,
        messages=[
            dict(
                role="assistant",
                content="نیازت رو بگو؛ بر اساس مشخصات ثبت‌شده چند گزینهٔ نزدیک پیشنهاد می‌دم."
                if guided
                else "برای چه کاری کفش می‌خوای و چه چیزی برات مهمه؟",
            )
        ],
    )


def question(kind, text, choices):
    return dict(kind=kind, text=text, choices=[dict(id=k, label=v) for k, v in choices])


def add_message(state, role, content):
    state["messages"] = [*state["messages"], dict(role=role, content=content)][-32:]


def remove_choices(state):
    if state["phase"] not in {"review", "results"}:
        return []
    intent = SearchIntent.model_validate(state["intent"])
    return ["remove:hard:" + k for k in intent.hard_filters.active() if not k.endswith("_exclusive")] + [
        "remove:pref:" + k for k in intent.preferences.model_dump(exclude_none=True) if k != "priorities"
    ]


@timed("graph_interpret")
def interpret(state: FlowState, config: RunnableConfig):
    conversation, request = state["conversation"], state["request"]
    conversation["rag_response"] = None
    conversation.pop("similarity_anchor", None)
    if request["action"] == "choice":
        choice = request["choice"]
        choices = {c["id"]: c["label"] for c in (conversation.get("question") or {}).get("choices", [])}
        if choice not in choices and choice not in remove_choices(conversation):
            raise InvalidTurn("این گزینه دیگر معتبر نیست؛ وضعیت گفتگو را تازه کن.")
        add_message(conversation, "user", choices.get(choice, "حذف یک شرط از خلاصهٔ نیازها"))
        return {"conversation": conversation, "selection": choice, "incoming": {}}
    if conversation["phase"] == "conflict" and not conversation.get("guided"):
        raise InvalidTurn("ابتدا تعارض شرط‌ها را با انتخاب یکی از گزینه‌ها حل کن.")
    message = request["message"]
    add_message(conversation, "user", message)
    from app.services.advisor_followup import patch
    from app.services.requirement_changes import removal_only

    removal = removal_only(message, conversation["intent"])
    if removal:
        conversation["intent"] = patch(
            SearchIntent.model_validate(conversation["intent"]), removal
        ).model_dump()
        return {"conversation": conversation, "incoming": {}, "selection": ""}
    neutral = {
        normalize(v)
        for v in ("ترجیحی ندارم", "ترجیح خاصی ندارم", "فرقی ندارد", "فرقی نداره", "no preference")
    }
    if (conversation.get("question") or {}).get("kind") == "priority" and normalize(
        message.strip(".!؟")
    ) in neutral:
        return {"conversation": conversation, "incoming": {}, "selection": "none"}
    if (conversation.get("question") or {}).get("kind") == "price_unverified":
        from app.services.intent_evidence import literal, price_only_requirement

        accepted = {
            "بله",
            "آره",
            "اره",
            "باشه",
            "قبوله",
            "ادامه بده",
            "بدون فیلتر قیمت ادامه بده",
            "yes",
            "continue without price filtering",
        }
        unsupported = conversation["intent"]["unsupported_requirements"]
        if (
            literal(message.strip(" .!?؟")) in accepted
            and unsupported
            and all(price_only_requirement(clause) for clause in unsupported)
        ):
            return {"conversation": conversation, "incoming": {}, "selection": "omit_unsupported"}
    try:
        from app.services.advisor_tools import catalog_tool_scope

        with catalog_tool_scope(conversation.get("guided", False)):
            incoming = extract_turn(
                message, conversation["intent"], conversation["question"], config["configurable"]["brands"]
            )
    except Exception as error:
        from app.services.search_intent import IntentUnavailable

        if not conversation.get("guided") or not isinstance(error, IntentUnavailable):
            raise
        from app.services.advisor_guidance import literal_recovery

        incoming = literal_recovery(message, config["configurable"]["brands"])
    collect_purchase(conversation, message, incoming)
    if conversation.get("guided"):
        from app.services.search_intent import recover_affordability

        recover_affordability(incoming, message)
    return {"conversation": conversation, "incoming": incoming.model_dump(), "selection": ""}


def combine(old, incoming):
    # Existing mandatory limits survive; current explicit soft preferences take precedence.
    hard, preferences, conflicts = merge_requirements(
        old.hard_filters, incoming.hard_filters, incoming.preferences, old.preferences
    )
    from app.services.semantic_preferences import merge as merge_semantic
    from app.services.semantic_preferences import render
    semantic_preferences = merge_semantic(old, incoming)
    semantic = render(semantic_preferences)
    evidence = dict(old.evidence)
    from app.services.semantic_preferences import clear_evidence, wishes
    old_semantic = wishes(old)
    changed = [key for key in ("brand", "budget", "appearance")
               if getattr(old_semantic, key) != getattr(semantic_preferences, key)]
    evidence = clear_evidence(evidence, changed)
    evidence.update(incoming.evidence)
    intent = SearchIntent(
        hard_filters=hard,
        preferences=preferences,
        semantic_query=semantic,
        semantic_preferences=semantic_preferences,
        unsupported_requirements=list(
            dict.fromkeys(old.unsupported_requirements + incoming.unsupported_requirements)
        )[:10],
        evidence=dict(list(evidence.items())[-20:]),
    )
    return intent, [c for c in conflicts if c["blocking"]]


@timed("graph_merge")
def merge(state: FlowState):
    c, selection = state["conversation"], state["selection"]
    old = SearchIntent.model_validate(c["intent"])
    if selection.startswith("remove:"):
        _, group, key = selection.split(":")
        from app.schemas.rag import FollowupDecision
        from app.services.advisor_followup import patch
        decision = FollowupDecision.model_validate(dict(
            kind="refine", clear_hard=[key] if group == "hard" else [],
            clear_preferences=[key] if group != "hard" else []))
        c["intent"] = patch(old, decision).model_dump()
    elif selection == "omit_semantic_unresolved":
        from app.services.semantic_preferences import render, wishes
        semantic = wishes(old)
        semantic.unresolved = []
        old.semantic_preferences = semantic
        old.semantic_query = render(semantic)
        c["intent"] = old.model_dump()
    elif selection == "omit_unsupported":
        old.unsupported_requirements = []
        from app.services.semantic_preferences import render, wishes
        semantic = wishes(old)
        # Only exact source spans can be removed deterministically here.
        for clause in c["intent"]["unsupported_requirements"]:
            semantic.context = semantic.context.replace(clause, "").strip()
        old.semantic_preferences = semantic
        old.semantic_query = render(semantic)
        c["intent"] = old.model_dump()
    elif selection in {"keep_previous", "use_incoming"}:
        pending = c["pending"]
        if pending.get("base"):
            old = SearchIntent.model_validate(pending["base"])
        if selection == "use_incoming":
            incoming = SearchIntent.model_validate(pending["incoming"])
            values = old.hard_filters.model_dump()
            for conflict in c["conflicts"]:
                key = conflict["field"]
                if key in {"brand", "category"}:
                    values[key] = getattr(incoming.hard_filters, key)
                else:
                    # Numeric conflict resolution is explicit; replace that conflicting interval.
                    dimensions = conflict.get("dimensions")
                    if dimensions is None:
                        _, _, detected = merge_requirements(
                            old.hard_filters, incoming.hard_filters, Preferences(), Preferences()
                        )
                        dimensions = [p for entry in detected for p in entry.get("dimensions", [])]
                    for prefix in dimensions:
                        if any(
                            getattr(incoming.hard_filters, prefix + "_" + side) is not None
                            for side in ("min", "max")
                        ):
                            for suffix in ("min", "max", "min_exclusive", "max_exclusive"):
                                values[prefix + "_" + suffix] = getattr(
                                    incoming.hard_filters, prefix + "_" + suffix
                                )
            from app.services.semantic_preferences import remove, render
            removed = []
            for conflict in c["conflicts"]:
                if conflict["field"] in {"brand", "category"}:
                    removed.append(conflict["field"])
                else:
                    removed.extend(key for prefix in conflict.get("dimensions", [conflict["field"]])
                                   for key in (prefix + "_min", prefix + "_max")
                                   if key in HardFilters.model_fields)
            semantic = remove(old, hard=removed)
            old.hard_filters = HardFilters.model_validate(values)
            old.semantic_preferences = semantic
            old.semantic_query = render(semantic)
            c["intent"] = combine(old, incoming)[0].model_dump()
        c["pending"], c["conflicts"] = None, []
    else:
        incoming = SearchIntent.model_validate(state["incoming"]) if not selection else SearchIntent()
        kind = (c.get("question") or {}).get("kind")
        if selection and kind == "activity":
            incoming.hard_filters = HardFilters.model_validate({"category": [selection]})
            # Semantic encoder needs an English descriptor for fixed UI selections.
            incoming.semantic_query = selection.replace("-", " ")
        elif selection and kind == "priority":
            c["preference_answered"] = True
            if selection != "none":
                key = {"light": "weight", "wide": "width", "soft": "cushion"}[selection]
                incoming.preferences = Preferences.model_validate({key: selection})
                incoming.semantic_query = {
                    "light": "lightweight shoes",
                    "wide": "roomy toe box shoes",
                    "soft": "soft foam shoes",
                }[selection]
        intent, conflicts = combine(old, incoming)
        c["pending"] = dict(incoming=incoming.model_dump()) if conflicts else None
        c["conflicts"] = conflicts
        if not conflicts:
            c["intent"] = intent.model_dump()
    return {"conversation": c}


@timed("graph_decide")
def decide(state: FlowState):
    c = state["conversation"]
    intent = SearchIntent.model_validate(c["intent"])
    from app.services.semantic_preferences import render, wishes
    semantic = wishes(intent)
    if (intent.semantic_preferences is not None or semantic.brand or semantic.budget
            or semantic.appearance or semantic.cleared or semantic.unresolved):
        intent.semantic_preferences = semantic
        intent.semantic_query = render(semantic)
        c["intent"] = intent.model_dump()
    if c.get("guided"):
        # Don't spend a question on optional preferences when we can already search.
        c["preference_answered"] = True
    if c["conflicts"]:
        c["phase"] = "conflict"
        c["question"] = question(
            "conflict",
            "شرط جدید با انتخاب قبلی سازگار نیست؛ کدام را نگه داریم؟",
            [
                ("keep_previous", "شرط‌های قبلی را نگه دار"),
                ("use_incoming", "شرط متناقض را با مقدار جدید جایگزین کن"),
            ],
        )
    elif semantic.unresolved:
        c["phase"] = "clarifying"
        c["question"] = question(
            "semantic_preferences",
            "بخشی از ترجیح قبلی مبهم است. برند ترجیحی، بودجه یا ظاهر مدنظرت را روشن‌تر بگو؛ نیازهای روشن قبلی حفظ شده‌اند.",
            [("omit_semantic_unresolved", "فقط بخش مبهم را حذف کن و با نیازهای روشن ادامه بده")],
        )
    elif intent.unsupported_requirements:
        from app.services.intent_evidence import price_only_requirement

        price_only = all(price_only_requirement(clause) for clause in intent.unsupported_requirements)
        c["phase"] = "clarifying"
        c["question"] = question(
            "price_unverified" if price_only else "unsupported",
            "کم‌هزینه بودن برات مهمه. این جست‌وجو هنوز فیلتر قیمت فروشگاه‌ها نداره؛ "
            "می‌تونم کفش‌ها رو با بقیهٔ نیازهات پیشنهاد بدم و قیمت رو از فروشگاه‌های هر کفش بررسی کنی. "
            "می‌خوای بدون فیلتر قیمت ادامه بدیم؟"
            if price_only
            else "این بخش از درخواست با داده‌های موجود قابل تأیید نیست. می‌تونی توضیحش رو تغییر بدی "
            "یا با انتخاب گزینهٔ زیر، بدون این بخش ادامه بدی؛ بقیهٔ نیازها حفظ می‌شن.",
            [
                (
                    "omit_unsupported",
                    "ادامه بدون فیلتر قیمت" if price_only else "بخش‌های غیرقابل‌بررسی را از درخواست حذف کن",
                )
            ],
        )
    elif not intent.hard_filters.category and not intent.preferences.usage:
        c["phase"] = "clarifying"
        c["question"] = question("activity", "بیشتر برای چه کاری کفش می‌خوای؟", ACTIVITIES)
    elif not (
        intent.preferences.model_dump(exclude_none=True, exclude={"priorities", "usage"})
        or any(k.startswith(("weight_", "drop_")) for k in intent.hard_filters.active())
        or c["preference_answered"]
    ):
        c["phase"] = "clarifying"
        c["question"] = question(
            "priority", "کدام ویژگی برات مهم‌تره؟ می‌تونی محدودیت وزن یا نیاز دیگری هم بنویسی.", PRIORITIES
        )
    else:
        c["phase"], c["question"] = "review", None
        c["preference_answered"] = True
    if c.get("guided") and c.get("question"):
        from app.services.advisor_guidance import cap_question

        cap_question(c)
        if c["question"] is None:
            return {"conversation": c}
    text = (
        c["question"]["text"]
        if c["question"]
        else "با نیازهایی که گفتی، گزینه‌های نزدیک رو در دیتاست بررسی می‌کنم."
        if c.get("guided")
        else "خلاصهٔ نیازها آماده است. شرط‌ها را بررسی کن و برای دیدن کفش‌ها تأیید کن."
    )
    add_message(c, "assistant", text)
    return {"conversation": c}


@timed("graph_recommend")
def recommend(state: FlowState, config: RunnableConfig):
    from app.services.recommendations import search
    from app.services.search import query_vector

    c = state["conversation"]
    if c["phase"] != "review":
        raise InvalidTurn("ابتدا نیازها را کامل و مرور کن.")
    intent = SearchIntent.model_validate(c["intent"])
    from app.services.semantic_preferences import render, wishes
    semantic = wishes(intent)
    if semantic.unresolved:
        raise InvalidTurn("ابتدا ترجیح مبهم را روشن کن یا حذف آن را انتخاب کن.")
    intent.semantic_preferences = semantic
    intent.semantic_query = render(semantic)
    c["intent"] = intent.model_dump()
    request = SearchRequest(q=intent.semantic_query or "Footwear search", mode="advisor", limit=9)
    encode: Callable = query_vector
    if c.get("similarity_anchor"):
        from app.repositories.recommendations import reference_vector

        vector = reference_vector(config["configurable"]["session"], c["similarity_anchor"])
        if vector is None:
            raise InvalidTurn(
                "بردار معتبرِ کفش مرجع موجود نیست؛ مرجع دیگری انتخاب کن یا گفتگو را از نو شروع کن."
            )

        def reference_encoder(_):
            return vector

        encode = reference_encoder

    search_engine = config["configurable"].get("recommendation_search", search)
    result = search_engine(config["configurable"]["session"], request, encode, validated_intent=intent)
    if c.get("guided"):
        from app.services.advisor_shopping import annotate

        annotate_shopping = config["configurable"].get("shopping_annotator", annotate)
        result = annotate_shopping(
            config["configurable"]["session"],
            result,
            intent.semantic_query,
        )
    c["previous_result"] = deepcopy(c.get("result"))
    c["previous_result_at"] = c.get("result_at")
    c["previous_result_version"] = c.get("result_version", 0)
    c["result_version"] = c.get("result_version", 0) + 1
    c["previous_products"] = c.get("current_products", [])
    c["previous_requirements"] = c.get("result_requirements", c["intent"])
    c["current_products"] = [
        dict(product_id=x["product_id"], name=x["name"], slug=x["slug"]) for x in result["items"]
    ]
    c["result_requirements"] = deepcopy(c["intent"])
    c["result"], c["phase"], c["question"] = result, "results", None
    c["rag_response"] = None
    c["result_at"] = datetime.now(timezone.utc).isoformat()
    c["comparison_targets"] = []
    c["pending_followup"] = None
    if not c.get("guided"):
        add_message(c, "user", "نیازها را تأیید می‌کنم؛ کفش‌ها را پیدا کن.")
    if not result["items"]:
        add_message(
            c,
            "assistant",
            "کفشی مطابق همهٔ شرط‌ها پیدا نشد؛ هیچ شرطی خودکار تغییر نکرده است. می‌توانی شرط‌های خلاصه را بازبینی کنی.",
        )
    elif result.get("shopping_notice"):
        add_message(c, "assistant", result["shopping_notice"])
    return {"conversation": c, "recommendation_pending": True}


def collect_purchase(c, message, incoming):
    """A size wish is a purchase check, never asserted stock or a model metric."""

    size = re.search(r"(?:سایز|size)\s*([0-9۰-۹٠-٩]{2}(?:[.٫][05۰۵])?)", message, re.I)
    if not size:
        return
    quote = size[0]
    c["purchase_requirements"] = [dict(kind="size", quote=quote, verified=False)]
    # Remove only size-only unsupported clauses. Medical/other clauses still block.
    remaining = []
    for clause in incoming.unsupported_requirements:
        compact = re.sub(
            r"(?:سایز|size|موجودی|موجود|inventory|availability|stock|اندازه|کفش|شماره|\d|[۰-۹٠-٩]|[\s.,:؛-])",
            "",
            clause,
            flags=re.I,
        )
        if compact:
            remaining.append(clause)
    strict = re.search(r"فقط|حتما|حتماً|باید|only|must", message, re.I) and re.search(
        r"موجود|stock|available", message, re.I
    )
    if strict:
        remaining.append(
            "موجودی سایز در فروشگاه قابل تأیید نیست؛ فقط با پذیرش نمایش مدل‌های بدون تأیید موجودی ادامه بده."
        )
    incoming.unsupported_requirements = list(dict.fromkeys(remaining))


@timed("graph_route_intent")
def route_intent(state: FlowState, config: RunnableConfig):
    from app.services import advisor_followup
    from app.services.search_intent import IntentUnavailable

    c, message = state["conversation"], state["request"]["message"]
    if c.get("guided") and normalize(message.strip(".!؟")) in {
        "ترجیحی ندارم",
        "ترجیح خاصی ندارم",
        "فرقی نداره",
        "no preference",
    }:
        add_message(c, "user", message)
        add_message(
            c,
            "assistant",
            "پس همین گزینه‌ها را با نیازهای فعلی نگه می‌داریم؛ مشخصات و قیمت‌های ثبت‌شده برای مقایسه در دسترس‌اند.",
        )
        return {"conversation": c, "finished": True}
    try:
        if c.get("guided") and len(normalize(message)) <= 2:
            from app.schemas.rag import FollowupDecision

            decision = FollowupDecision(kind="clarify")
        else:
            decision = advisor_followup.route(message, c, config["configurable"]["brands"])
        from app.services.advisor_references import resolve

        decision = resolve(message, c, decision)
    except AIQuotaExceeded:
        raise
    except ValueError:
        decision = None
    except Exception as error:
        raise IntentUnavailable("advisor_followup_unavailable") from error
    add_message(c, "user", message)
    c["rag_response"] = None
    c["followup"] = decision.model_dump() if decision else {"kind": "clarify"}
    if decision and decision.kind == "clarify":
        c["pending_followup"] = dict(
            kind=decision.clarification_kind or "answer",
            attributes=decision.attributes,
            scope=decision.scope,
            question=message,
        )
    elif decision:
        c["pending_followup"] = None
    return {"conversation": c}


@timed("graph_refine_search")
def refine_search(state: FlowState, config: RunnableConfig):

    from app.schemas.rag import FollowupDecision
    from app.services import advisor_followup
    from app.services.rag_context import retrieve

    c = state["conversation"]
    decision = FollowupDecision.model_validate(c["followup"])
    if decision.kind != "similar":
        c.pop("similarity_anchor", None)
    old = advisor_followup.patch(SearchIntent.model_validate(c["intent"]), decision)
    if decision.kind == "similar":
        ids = advisor_followup.targets(c, decision)
        if len(ids) != 1:
            return clarify_followup(state)
        data = retrieve(config["configurable"]["session"], ids, allow_ineligible=True)
        doc = data["docs"].get(ids[0])
        if not doc:
            return clarify_followup(state)
        decision.delta.semantic_query = doc.name + "; " + decision.delta.semantic_query
        if re.search(r"سبک.?تر|lighter", state["request"]["message"], re.I):
            metric = doc.facts["measurements"].get("weight_g", {})
            if metric.get("unit") != "g" or metric.get("provenance", {}).get("origin") not in {
                "lab_measured",
                "manufacturer_stated",
            }:
                return clarify_followup(
                    state, "وزن معتبر این گزینه موجود نیست؛ نمی‌توانم سبک‌تر بودن را تأیید کنم."
                )
            bound = metric["value"]
            if old.hard_filters.weight_max is None or bound <= old.hard_filters.weight_max:
                old.hard_filters.weight_max = bound
                old.hard_filters.weight_max_exclusive = True
        c["similarity_anchor"] = ids[0]
    collect_purchase(c, state["request"]["message"], decision.delta)
    intent, conflicts = combine(old, decision.delta)
    c["conflicts"] = conflicts
    c["pending"] = dict(incoming=decision.delta.model_dump(), base=old.model_dump()) if conflicts else None
    if not conflicts:
        c["intent"] = intent.model_dump()
    c["rag_response"] = None
    return {"conversation": c}


def clarify_followup(
    state, text="منظورت کدام گزینه است؟ شماره یا نام دقیق کفش را بنویس؛ برای مقایسه شمارهٔ هر دو را مشخص کن."
):
    c = state["conversation"]
    if c.get("guided"):
        from app.services.advisor_guidance import MAX_QUESTIONS

        if c.get("clarification_count", 0) >= MAX_QUESTIONS:
            text = "گزینه‌های قبلی و نیازهایت حفظ شده‌اند. برای بررسی دقیق این بخش هنوز مرجع روشنی ندارم؛ نام کامل یا شمارهٔ کفش را می‌توانی در پیام بعد بنویسی."
        else:
            c["clarification_count"] = c.get("clarification_count", 0) + 1
    add_message(c, "assistant", text)
    c["followup"] = {"kind": "clarify"}
    return {"conversation": c}


@timed("graph_respond")
def respond(state: FlowState, config: RunnableConfig):
    from app.repositories.recommendations import eligible
    from app.schemas.rag import FollowupDecision
    from app.services import advisor_followup, rag_generation

    c, session = state["conversation"], config["configurable"]["session"]
    extra = []
    is_recommendation = state["request"]["action"] == "confirm" or state.get("recommendation_pending", False)
    if is_recommendation:
        if not c["current_products"]:
            return {"conversation": c}
        ids, kind, attributes = [x["product_id"] for x in c["current_products"]], "recommendation", None
        requirements = deepcopy(c["intent"])
    else:
        decision = FollowupDecision.model_validate(c["followup"])
        if decision.kind == "clarify":
            return clarify_followup(state)
        ids = advisor_followup.targets(c, decision)
        kind, attributes = decision.kind, decision.attributes or ["weight", "drop"]
        from app.services.advisor_memory import result_requirements

        requirements = result_requirements(c, decision.scope)
        if kind == "why_not":
            requirements = deepcopy(c["intent"])
            product = advisor_followup.catalog_target(session, decision.catalog_name)
            if not product:
                return clarify_followup(
                    state, "نام این مدل در کاتالوگ یکتا نیست یا پیدا نشد؛ نام کامل مدل و نسلش را بنویس."
                )
            ids = [product.id]
            hard = HardFilters.model_validate(c["intent"]["hard_filters"])
            passes = bool(eligible(session, hard, identifiers=ids))
            shown = any(x["product_id"] == product.id for x in c["current_products"])
            reason = (
                "این مدل در نتیجه‌های فعلی نمایش داده شده است."
                if shown
                else "این مدل شرط‌های قطعی فعلی را با دادهٔ معتبر رعایت نمی‌کند یا دادهٔ لازم برای تأیید آن‌ها موجود نیست."
                if not passes
                else "این مدل اکنون از فیلترهای قطعی عبور می‌کند؛ نمایش فقط 9 گزینهٔ اول است و خروج از آن‌ها به معنی نامناسب بودن قطعی نیست. رتبهٔ خارج از نتیجه محاسبه یا ادعا نشده است."
            )
            extra.append(
                dict(
                    key=f"{product.id}:absence",
                    pids=ids,
                    field="result_membership",
                    value=shown,
                    unit=None,
                    phrases=[f"{product.name}: {reason}"],
                    provenance={"source": "sql_eligibility_and_result_snapshot"},
                    mandatory=True,
                )
            )
        if not ids:
            return clarify_followup(state)
        c["comparison_targets"] = ids
    requirements["purchase_requirements"] = c.get("purchase_requirements", [])
    previous_scope = not is_recommendation and decision.scope == "previous"
    requirements["snapshot_scope"] = "previous" if previous_scope else "current"
    score_result = (
        c.get("previous_result")
        if not is_recommendation and decision.scope == "previous"
        else c.get("result")
    )
    result = (
        score_result if kind == "recommendation" or "score" in (attributes or []) or previous_scope else None
    )
    if state["request"].get("defer_explanation") and kind == "recommendation":
        from app.services.ai_jobs import enqueue

        c["explanation_job_id"] = enqueue(
            session,
            config["configurable"]["owner"],
            dict(
                identifiers=ids,
                kind=kind,
                message=state["request"].get("message", ""),
                requirements=requirements,
                result=result,
                attributes=attributes,
                extra_facts=extra,
            ),
        )
        c["rag_response"] = None
        return {"conversation": c}
    response = rag_generation.answer(
        session,
        identifiers=ids,
        kind=kind,
        message=state["request"].get("message", ""),
        requirements=requirements,
        result=result,
        attributes=attributes,
        extra_facts=extra,
    )
    if response.get("invalidated_product_ids") and kind == "recommendation":
        invalid = set(response["invalidated_product_ids"])
        c["result"]["items"] = [x for x in c["result"]["items"] if x["product_id"] not in invalid]
        c["result"]["returned"] = len(c["result"]["items"])
        c["current_products"] = [x for x in c["current_products"] if x["product_id"] not in invalid]
        c["result"]["degraded_reason"] = "catalog_changed_during_generation"
    c["rag_response"] = response
    add_message(c, "assistant", response["answer"])
    return {"conversation": c}


builder = StateGraph(FlowState)
builder.add_node("interpret", interpret)
builder.add_node("merge", merge)
builder.add_node("decide", decide)
builder.add_node("recommend", recommend)
builder.add_node("route_intent", route_intent)
builder.add_node("refine_search", refine_search)
builder.add_node("respond", respond)
builder.add_conditional_edges(
    START,
    lambda state: (
        END
        if state["request"]["action"] == "confirm"
        and state["conversation"].get("guided")
        and state["conversation"]["phase"] == "results"
        else "recommend"
        if state["request"]["action"] == "confirm"
        else "route_intent"
        if state["request"]["action"] == "message"
        and state["conversation"].get("current_products")
        and state["conversation"]["phase"] == "results"
        else "interpret"
    ),
)
builder.add_conditional_edges(
    "route_intent",
    lambda s: (
        END
        if s.get("finished")
        else "refine_search"
        if s["conversation"]["followup"]["kind"] in {"refine", "similar"}
        else "respond"
    ),
)
builder.add_conditional_edges(
    "refine_search", lambda s: END if s["conversation"]["followup"]["kind"] == "clarify" else "decide"
)
builder.add_edge("interpret", "merge")
builder.add_edge("merge", "decide")
builder.add_conditional_edges(
    "decide",
    lambda s: (
        "recommend" if s["conversation"].get("guided") and s["conversation"]["phase"] == "review" else END
    ),
)
builder.add_edge("recommend", "respond")
builder.add_edge("respond", END)
graph = builder.compile()


def run(conversation, request, session, brands, *, owner=None):
    conversation = validated_state(conversation)
    # Lazy upgrade existing persisted JSON; no table/schema rewrite.
    conversation.setdefault(
        "current_products",
        [
            dict(product_id=x["product_id"], name=x["name"], slug=x["slug"])
            for x in (conversation.get("result") or {}).get("items", [])
        ],
    )
    conversation.setdefault("previous_products", [])
    conversation.setdefault("purchase_requirements", [])
    conversation["schema_version"] = 3
    conversation["current_user_message"] = request.get("message", "")
    conversation.pop("explanation_job_id", None)
    with tracing_context(enabled=False):
        result = graph.invoke(
            {"conversation": deepcopy(conversation), "request": request, "incoming": {}, "selection": ""},
            {"configurable": {"session": session, "brands": brands, "owner": owner}, "recursion_limit": 8},
        )
    return validated_state(result["conversation"])
