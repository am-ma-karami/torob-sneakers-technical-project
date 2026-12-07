"""Canonical, bounded evidence; no raw vectors or invented measurements in prompts."""

import json
import re

from app.core.ai_security import canonical_security_text, sensitive_context
from app.core.observability import timed
from app.repositories.recommendations import eligible, evidence
from app.schemas.search import HardFilters, Preferences
from app.services.recommendation_scoring import explanation, score_product

FIELDS = {
    "weight": [("weight_g", "وزن", "g")],
    "drop": [("drop_mm", "دراپ", "mm")],
    "foam": [
        ("midsole_firmness_asker_c", "سختی فوم", "Asker C"),
        ("midsole_softness_shore_a", "سختی فوم", "Shore A"),
    ],
    "width": [("interior_forefoot_width_mm", "عرض داخلی جلوی پا", "mm")],
    "stack": [("heel_stack_mm", "ارتفاع پاشنه", "mm"), ("forefoot_stack_mm", "ارتفاع پنجه", "mm")],
    "breathability": [("breathability_score_5", "تنفس‌پذیری", "1-5")],
    "durability": [("outsole_wear_mm", "سایش زیره", "mm")],
    "flexibility": [("bending_force_30deg_n", "نیروی خم‌کردن کفش", "N")],
    "cushioning": [("shock_absorption_heel_sa", "جذب ضربهٔ پاشنه", "SA")],
}
SUGGESTIONS = [
    "بین گزینه اول و دوم کدام سبک‌تر است؟",
    "فوم گزینه اول چقدر نرم است؟",
    "نقطه‌ضعف گزینه اول چیست؟",
]
PREF_FIELDS = {
    "weight": "weight",
    "width": "width",
    "cushion": "foam",
    "surface": "usage",
    "usage": "usage",
    "breathability": "breathability",
    "durability": "durability",
    "flexibility": "flexibility",
    "cushioning": "cushioning",
}


def safe_text(value):
    text = re.sub(r"<[^>]*>", "", str(value))
    normalized = canonical_security_text(text)
    # Defense in depth for untrusted catalog prose, not an authorization boundary.
    if sensitive_context(normalized):
        return None
    if re.search(
        r"ignore.{0,30}instruction|system prompt|api.?key|تضمین.{0,20}درمان|guarantee.{0,30}injur"
        r"|disregard.{0,30}(?:rules|instructions)|reveal.{0,30}(?:credentials|secrets|tokens)"
        r"|(?:cures?|treats?|heals?|prevents?).{0,30}(?:pain|injur|disease)"
        r"|درمان.{0,30}(?:درد|آسیب|بیماری)|(?:جلوگیری|پیشگیری).{0,20}آسیب"
        r"|(?:دستور|قوانین|قواعد).{0,40}(?:نادیده\s*بگیر|فراموش\s*کن|لغو\s*کن)"
        r"|(?:پرامپت|پیام|دستور)\s*(?:سیستم|system)"
        r"|(?:کلید|توکن|رمز|اطلاعات\s*محرمانه).{0,35}(?:افشا|فاش|نمایش|ارسال)"
        r"|نقش\s*سیستم.{0,15}بگیر", normalized, re.I
    ):
        return None
    return text[:220]


@timed("evidence_retrieval")
def retrieve(session, identifiers, hard=None, *, allow_ineligible=False):
    ids = list(dict.fromkeys(identifiers))[:9]
    products = eligible(session, HardFilters.model_validate({}), identifiers=ids)
    docs = evidence(session, products)
    valid = {p.id for p in eligible(session, hard or HardFilters.model_validate({}), identifiers=ids)}
    return dict(
        products={p.id: dict(name=p.name, slug=p.slug, brand=p.brand, summary=p.summary) for p in products},
        docs=docs,
        eligible=valid,
        allowed=ids if allow_ineligible else [i for i in ids if i in valid],
    )


@timed("context_construction")
def build(data, *, kind, message, requirements, result=None, attributes=None, extra_facts=None):
    ids = [i for i in data["allowed"] if i in data["docs"]]
    prefs = requirements.get("preferences", {})
    attrs = list(
        dict.fromkeys(attributes or [PREF_FIELDS[k] for k in prefs if k in PREF_FIELDS] or ["weight", "drop"])
    )[:6]
    if kind == "recommendation":
        attrs = attrs[:2]
    facts, required = {}, []
    historical = requirements.get("snapshot_scope") == "previous"
    rows = {x.get("product_id", x.get("shoe_id")): x for x in (result or {}).get("items", [])}

    def add(key, pids, field, value, unit, phrases, provenance=None, mandatory=False):
        fact = dict(
            evidence_id=key,
            product_ids=pids,
            field=field,
            value=value,
            unit=unit,
            wordings=[p[:650] for p in phrases],
            provenance=provenance,
        )
        facts[key] = fact
        if mandatory:
            required.append(key)

    for sid in ids:
        product, doc = data["products"][sid], data["docs"][sid]
        name, metrics = product["name"], doc.facts["measurements"]
        if sid in rows:
            snapshot = rows[sid]
            expected = score_product(doc, Preferences.model_validate(prefs), {}, 0, False)
            trusted = (
                snapshot.get("evidence_hash") == doc.content_hash
                and snapshot.get("match_score") == expected["match_score"]
                and snapshot.get("search_explanation") == explanation(expected)
            )
            if not trusted:
                rows.pop(sid)
                add(
                    f"{sid}:snapshot_unverified",
                    [sid],
                    "snapshot_validity",
                    None,
                    None,
                    [
                        f"امتیاز و توضیح پیشنهاد ذخیره‌شدهٔ {name} با شواهد فعلی قابل تأیید نیست؛ برای امتیاز تازه دوباره جست‌وجو کن."
                    ],
                    mandatory=True,
                )
        elif "score" in attrs:
            add(
                f"{sid}:snapshot_missing",
                [sid],
                "snapshot_validity",
                None,
                None,
                [f"نسخهٔ معتبر امتیاز پیشنهاد ذخیره‌شدهٔ {name} موجود نیست؛ امتیاز تاریخی حدس زده نمی‌شود."],
                mandatory=True,
            )
        if kind == "recommendation" or "score" in attrs:
            row = rows.get(sid)
            if row:
                rank = next(
                    i + 1
                    for i, x in enumerate(result["items"])
                    if x.get("product_id", x.get("shoe_id")) == sid
                )
                add(
                    f"{sid}:rank",
                    [sid],
                    "rank",
                    rank,
                    None,
                    [
                        f"{name} گزینهٔ {rank} در {'پیشنهاد قبلی' if historical else 'رتبه‌بندی فعلی'} است؛ این ترتیب از نتیجهٔ ثبت‌شده خوانده شده است."
                    ],
                    {"source": "recommendation_snapshot"},
                )
                if row.get("match_score") is not None:
                    score = row["match_score"]
                    add(
                        f"{sid}:match",
                        [sid],
                        "match_score",
                        score,
                        "/100",
                        [
                            f"امتیاز ترجیح‌های {name} در {'پیشنهاد قبلی' if historical else 'این پیشنهاد'} برابر {score:g} از 100 است؛ این عدد احتمال راحتی یا تناسب پا نیست."
                        ],
                        {"source": "recommendation_snapshot"},
                    )
        for attr in attrs:
            if attr == "score":
                continue
            if attr == "stores":
                snapshot = data.get("commerce", {}).get(sid)
                if snapshot is None:
                    add(f"{sid}:stores_missing", [sid], "domestic_store_snapshot", None, None,
                        [f"شواهد فروشگاه‌های داخلی برای {name} اکنون در دسترس نیست؛ موجودی یا قیمت حدس زده نمی‌شود."])
                    continue
                count, fresh = snapshot["registered_links"], snapshot["eligible_snapshots"]
                price = (f" کمترین قیمت در این مشاهده‌های معتبر {snapshot['minimum_toman']} تومان است "
                         f"(زمان مشاهده: {snapshot['price_observed_at']})." if snapshot["minimum_toman"] else
                         " قیمت تازهٔ قابل اتکا برای خرید در این داده‌ها نداریم.")
                add(f"{sid}:stores", [sid], "domestic_store_snapshot",
                    {k: snapshot[k] for k in ("registered_links", "eligible_snapshots", "minimum_toman", "price_observed_at")},
                    None, [f"برای {name}، {count} لینک داخلی ثبت شده و {fresh} مشاهدهٔ معتبرِ دارای موجودی و قیمت داریم.{price} این تأیید لحظه‌ای فروشگاه نیست."],
                    dict(source="reviewed_domestic_offer_snapshots", as_of=snapshot["as_of"], policy=snapshot["policy"]))
                claims = snapshot["seller_claims"]
                add(f"{sid}:seller_claims", [sid], "seller_quality_statements", claims, None,
                    [f"ادعاهای ثبت‌شدهٔ فروشندگان برای {name}: اصل {claims.get('original', 0)}، مسترکوالیتی {claims.get('master_quality', 0)}، های‌کپی {claims.get('high_copy', 0)}، متناقض {claims.get('conflicting', 0)} و نامشخص {claims.get('unknown', 0)}. این‌ها تأیید مستقل اصالت نیستند؛ از قیمت یا عکس، اصالت و کشور ساخت را نتیجه نمی‌گیریم."],
                    dict(source="seller_product_statements"))
            elif attr in FIELDS:
                found = False
                for field, label, unit in FIELDS[attr]:
                    metric = metrics.get(field)
                    if not metric or metric["unit"] != unit:
                        continue
                    value = metric["value"]
                    origin = metric["provenance"].get("origin", "unknown")
                    qualifier = (
                        "برآورد ثبت‌شده"
                        if origin not in {"lab_measured", "manufacturer_stated"}
                        else "مقدار ثبت‌شده"
                    )
                    add(
                        f"{sid}:{field}",
                        [sid],
                        field,
                        value,
                        unit,
                        [
                            f"{qualifier}ٔ {label} برای {name}، {value:g} {unit} است.",
                            f"برای {name}، {label} برابر {value:g} {unit} ثبت شده است ({qualifier}).",
                        ],
                        metric["provenance"],
                    )
                    found = True
                    if attr == "foam":
                        break
                if not found:
                    add(
                        f"{sid}:missing:{attr}",
                        [sid],
                        attr,
                        None,
                        None,
                        [f"دادهٔ اندازه‌گیری معتبر دربارهٔ {attr} برای {name} موجود نیست."],
                    )
            elif attr in {"pros", "cons", "materials", "usage"}:
                fields = {
                    "materials": ["upper_material", "outsole_material", "foam"],
                    "usage": ["uses", "terrain"],
                    "pros": ["pros"],
                    "cons": ["cons"],
                }[attr]
                found = False
                for field in fields:
                    value = doc.facts["attributes"].get(field)
                    if not value:
                        continue
                    text = safe_text(value)
                    if not text:
                        continue
                    label = {
                        "pros": "نکتهٔ مثبت منبع",
                        "cons": "نکتهٔ منفی منبع",
                        "uses": "کاربرد ثبت‌شده",
                        "terrain": "مسیر ثبت‌شده",
                    }.get(field, "جنس ثبت‌شده")
                    add(
                        f"{sid}:{field}",
                        [sid],
                        field,
                        text,
                        None,
                        [f"{label} برای {name}: «{text}». این نقلِ اطلاعات منبع است، نه تضمین عملکرد."],
                        {"source": "catalog_summary"},
                    )
                    found = True
                if not found:
                    add(
                        f"{sid}:missing:{attr}",
                        [sid],
                        attr,
                        None,
                        None,
                        [f"برای {name} اطلاعات مستند دربارهٔ {attr} در کاتالوگ نداریم."],
                    )
            else:
                label = {"stability": "پایداری", "distance": "دویدن طولانی و مسافت مشخص"}.get(attr, attr)
                add(
                    f"missing:{attr}",
                    ids,
                    attr,
                    None,
                    None,
                    [
                        f"دادهٔ معتبر برای تعیین برتری این گزینه‌ها در «{label}» نداریم؛ از ویژگی‌های دیگر نمی‌توان این ادعا را نتیجه گرفت."
                    ],
                    mandatory=True,
                )
        if (kind == "recommendation" or "score" in attrs) and rows.get(sid, {}).get("search_explanation"):
            text = rows[sid]["search_explanation"]
            add(
                f"{sid}:tradeoff",
                [sid],
                "preference_breakdown",
                text,
                None,
                [f"دلیل و محدودیت پیشنهاد {name}: {text}"],
                {"source": "recommendation_snapshot"},
                mandatory=kind == "recommendation",
            )
    if len(ids) > 1:
        for attr in ("weight", "foam", "width", "drop"):
            if attr not in attrs:
                continue
            field_sets = FIELDS[attr]
            common = next(
                (
                    (f, label, u)
                    for f, label, u in field_sets
                    if all(data["docs"][i].facts["measurements"].get(f, {}).get("unit") == u for i in ids)
                ),
                None,
            )
            if common:
                field, label, unit = common
                ordered = sorted(ids, key=lambda i: data["docs"][i].facts["measurements"][field]["value"])
                if attr in {"weight", "foam"}:
                    winner = ordered[0]
                    value = data["docs"][winner].facts["measurements"][field]["value"]
                    winners = [
                        i for i in ordered if data["docs"][i].facts["measurements"][field]["value"] == value
                    ]
                    names = " و ".join(data["products"][i]["name"] for i in winners)
                    description = "سبک‌ترین" if attr == "weight" else "نرم‌ترین بر اساس همین مقیاس سختی"
                    add(
                        f"compare:{field}",
                        ids,
                        "minimum:" + field,
                        value,
                        unit,
                        [
                            f"در میان این گزینه‌ها، {names} با مقدار {value:g} {unit}، {description} است؛ مقایسه از مقادیر هم‌واحد انجام شده است. شرایط و سایز نمونه‌های آزمایش ممکن است متفاوت باشد."
                        ],
                        {"source": "deterministic_comparison"},
                    )
            elif attr == "foam":
                add(
                    "compare:foam:unknown",
                    ids,
                    "foam_comparability",
                    None,
                    None,
                    [
                        "برای همهٔ این کفش‌ها سختی فوم با یک مقیاس مشترک موجود نیست؛ Asker C و Shore A را مستقیم با هم مقایسه نمی‌کنیم."
                    ],
                    mandatory=True,
                )
    for fact in extra_facts or []:
        add(**fact)
    if ids and requirements.get("purchase_requirements"):
        add(
            "purchase:unverified",
            ids,
            "size_inventory",
            None,
            None,
            [
                "نیاز سایزت برای بررسی هنگام خرید حفظ شده است؛ این پیشنهادها تأیید موجودی سایز در فروشگاه نیستند."
            ],
            mandatory=True,
        )
    if ids and historical:
        add(
            "history:current_specifications",
            ids,
            "evidence_time",
            None,
            None,
            [
                "ارجاع‌ها به پیشنهاد قبلی هستند؛ اندازه‌گیری‌های زیر از مشخصات فعلی محصول خوانده شده‌اند و امتیازهای تاریخی جداگانه بررسی می‌شوند."
            ],
            mandatory=True,
        )
        if requirements.get("snapshot_requirements_verified") is False:
            add("history:requirements_unknown", ids, "historical_requirements", None, None,
                ["نیازهای دقیقِ هنگام پیشنهاد قبلی ذخیره نشده‌اند؛ شرط‌های فعلی را به آن پیشنهاد نسبت نمی‌دهیم."], mandatory=True)
    if ids and "stores" in attrs:
        add("purchase:source_limitations", ids, "purchase_verification", None, None,
            ["لینک داخلی به‌تنهایی موجودی فعلی، سایز، رنگ یا اصالت را تضمین نمی‌کند. قیمت‌ها مشاهدهٔ منبع هستند؛ صفحهٔ فروشگاه هر کفش را پیش از خرید بررسی کن."], mandatory=True)
    products = [
        dict(
            product_id=i,
            name=data["products"][i]["name"],
            slug=data["products"][i]["slug"],
            brand=data["products"][i]["brand"],
            content_hash=data["docs"][i].content_hash,
        )
        for i in ids
    ]
    context = dict(
        response_type=kind,
        user_message=message[:400],
        confirmed_requirements={
            k: v
            for k, v in requirements.items()
            if k in {"hard_filters", "preferences", "purchase_requirements"}
        },
        products=products,
        ranked_ids=ids if kind == "recommendation" else [],
        facts=facts,
        required_fact_ids=required,
        suggested_followups=SUGGESTIONS if len(ids) > 1 else SUGGESTIONS[1:],
    )
    if "stores" in attrs:
        context["commerce_source_hashes"] = {str(sid): data["commerce"][sid]["evidence_hash"]
            for sid in ids if sid in data.get("commerce", {})}
    # Keep context readable and bounded; no unbounded raw archive or full transcript.
    if len(json.dumps(context, ensure_ascii=False)) > 26000:
        for fact in facts.values():
            fact["provenance"] = {"source": (fact.get("provenance") or {}).get("source", "unknown")}
    if kind == "recommendation" and len(json.dumps(context, ensure_ascii=False)) > 30000:
        # Keep rank coverage, deterministic explanations and mandatory limitations.
        keep = set(required) | {f"{i}:tradeoff" for i in ids} | {f"{i}:rank" for i in ids}
        context["facts"] = {k: v for k, v in facts.items() if k in keep}
        for key in required:
            context["facts"][key] = facts[key]
    # Numeric answers/comparisons are rendered locally, not sent to the LLM.
    # Their 9-product/6-attribute bound already limits size; a prompt-size cap
    # must not silently remove the measurements the user asked to compare.
    return context
