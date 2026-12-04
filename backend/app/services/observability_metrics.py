"""Versioned SLIs: explicit populations, missing data and provisional targets."""

import math
from collections import Counter
from typing import NotRequired, TypedDict

METRIC_VERSION = "rad-observability-v2"


def ratio(numerator, denominator):
    return dict(numerator=numerator, denominator=denominator,
                value=round(100*numerator/denominator, 4) if denominator else None)


def percentile(values, p):
    values = sorted(v for v in values if type(v) in (int, float) and math.isfinite(v) and v >= 0)
    if not values:
        return None
    index = (len(values)-1)*p
    lower = int(index)
    return round(values[lower] + (values[min(lower+1, len(values)-1)]-values[lower])*(index-lower), 3)


def stage_summary(traces):
    groups: dict[str, list] = {}
    for row in traces:
        for span in row.get("spans", []):
            groups.setdefault(span["name"], []).append((span, row.get("id")))
    result = {}
    for name, entries in sorted(groups.items()):
        spans = [s for s, _ in entries]
        durations = [s["elapsed_ms"] for s in spans if s.get("status") in {"ok", "error", "cancelled"}
                     and type(s.get("elapsed_ms")) in {int, float} and math.isfinite(s["elapsed_ms"]) and s["elapsed_ms"] >= 0]
        example = next((identifier for s, identifier in entries if s["status"] == "error"),
                       next((identifier for s, identifier in entries if s["status"] != "ok"), entries[0][1]))
        result[name] = dict(count=len(spans), ok=sum(s["status"] == "ok" for s in spans),
            errors=sum(s["status"] == "error" for s in spans), cancelled=sum(s["status"] == "cancelled" for s in spans),
            unfinished=sum(s["status"] == "running" for s in spans), timed=len(durations),
            p50_ms=percentile(durations, .5), p95_ms=percentile(durations, .95),
            error_categories=dict(Counter(s.get("error_category") or "unclassified" for s in spans if s["status"] == "error")),
            example_trace_id=example)
    return result


def summarize(traces, window_seconds=86400):
    roots = [r for r in traces if r["operation"] in {"search", "advisor"}]
    valid = [r for r in roots if not r.get("cancelled") and (200 <= r["http_status"] < 400 or r["http_status"] >= 500)]
    records = [e for r in traces for e in r.get("records", [])]
    calls = [e for e in records if e.get("event") == "ai_call" and e.get("admitted") is True]
    denied = [e for e in records if e.get("event") == "ai_rejected" or (
        e.get("event") == "ai_call" and e.get("status") == "quota" and not e.get("admitted"))]
    measured = [e for e in calls if all(type(e.get(k)) is int and e[k] >= 0 for k in ["input_tokens", "output_tokens"])]
    searches = [e for e in records if e.get("event") == "search_outcome" and e.get("outcome") in {"ok", "no_matches", "manual_filter_only"}]
    validations = [s for r in traces for s in r.get("spans", []) if s["name"] == "response_validation"]
    intents = [s for r in traces for s in r.get("spans", []) if s["name"] == "intent_validation"]
    graph_steps = [sum(s["name"].startswith("graph_") for s in r.get("spans", [])) for r in roots
                   if r["operation"] == "advisor" and any(s["name"].startswith("graph_") for s in r.get("spans", []))]
    rag = [e for e in records if e.get("event") == "rag_outcome"]
    complete = [r for r in traces if not r.get("dropped_spans", 0) and not r.get("dropped_events", 0)
                and all(s.get("status") != "running" for s in r.get("spans", []))]
    return dict(version=METRIC_VERSION, request_count=len(roots), trace_count=len(traces),
        stages=stage_summary(traces),
        cancelled_requests=sum(r.get("cancelled") is True for r in roots),
        requests_per_second=round(len(roots)/window_seconds, 6),
        availability=ratio(sum(r["http_status"] < 400 for r in valid), len(valid)),
        rejected=ratio(sum(400 <= r["http_status"] < 500 for r in roots), len(roots)),
        retrieval_yield=ratio(sum(e.get("returned", 0) > 0 for e in searches), len(searches)),
        grounding_acceptance=ratio(sum(s["status"] == "ok" for s in validations), len(validations)),
        fallback_rate=ratio(sum(e.get("fallback") is True for e in rag), len(rag)),
        capacity_rejection=ratio(len(denied), len(calls)+len(denied)),
        trace_health=ratio(len(complete), len(traces)),
        token_coverage=ratio(len(measured), len(calls)),
        input_tokens=sum(e["input_tokens"] for e in measured) if len(measured) == len(calls) else None,
        output_tokens=sum(e["output_tokens"] for e in measured) if len(measured) == len(calls) else None,
        provider_admissions=len(calls),
        provider_success=ratio(sum(e.get("status") == "ok" for e in calls), len(calls)),
        intent_acceptance=ratio(sum(s["status"] == "ok" for s in intents), len(intents)),
        graph_steps=dict(n=len(graph_steps), mean=round(sum(graph_steps)/len(graph_steps), 3) if graph_steps else None,
                        p95=percentile(graph_steps, .95)),
        outcome_counts=dict(Counter(r["outcome"] for r in roots)),
        latency={op:dict(n=len(rows), p50_ms=percentile([r["elapsed_ms"] for r in rows], .5),
                            p95_ms=percentile([r["elapsed_ms"] for r in rows], .95),
                            assessment="insufficient_sample" if len(rows) < 30 else "measured")
                 for op in ["search", "advisor", "explanation"]
                 for rows in [[r for r in traces if r["operation"] == op and not r.get("cancelled") and 200 <= r["http_status"] < 400]]})


class MetricDefinition(TypedDict):
    key: str
    title: str
    formula: str
    unit: str
    target: int | None
    note: str
    direction: NotRequired[str]
    minimum: NotRequired[int]


DEFINITIONS: list[MetricDefinition] = [
    dict(key="availability", title="دسترس‌پذیری فنی", formula="پاسخ‌های 2xx/3xx ÷ پاسخ‌های 2xx/3xx و 5xx", unit="%", target=99,
         direction="gte", minimum=30, note="4xx، لغو و polling توضیح در مخرج نیستند؛ این معیار دقت پیشنهاد نیست."),
    dict(key="retrieval_yield", title="بازیابی دارای نتیجه", formula="بازیابی‌های دارای کفش ÷ بازیابی‌های موفق یا بدون نتیجه", unit="%", target=None,
         note="صفر نتیجه می‌تواند پاسخ درست به شرط‌های سخت باشد؛ هدف عمومی ندارد."),
    dict(key="grounding_acceptance", title="پذیرش اعتبارسنجی RAG", formula="خروجی‌های پذیرفته‌شده ÷ دفعات اعتبارسنجی خروجی مدل", unit="%", target=99,
         direction="gte", minimum=30, note="فقط صحت فنی استناد؛ تناسب واقعی کفش یا داوری انسانی نیست."),
    dict(key="fallback_rate", title="پاسخ جایگزین", formula="پاسخ‌های fallback ÷ پاسخ‌های مسیر RAG", unit="%", target=5,
         direction="lte", minimum=30, note="fallback داده‌های معتبر را حفظ می‌کند؛ علت آن در trace مشخص است."),
    dict(key="capacity_rejection", title="رد به علت سقف پردازش", formula="پذیرش‌های ردشده ÷ کل تلاش‌های پذیرش مدل", unit="%", target=5,
         direction="lte", minimum=30, note="شاخص فشار ظرفیت/سهمیه است، نه اندازه‌گیری مصرف CPU."),
    dict(key="trace_health", title="trace بدون قطع یا حذف رویداد", formula="traceهای بدون قطع/حذف ÷ traceهای ذخیره‌شده", unit="%", target=100,
         direction="gte", minimum=30, note="پوشش کل ترافیک نیست؛ خطای ذخیره‌سازی جدا نمایش داده می‌شود."),
    dict(key="token_coverage", title="پوشش گزارش توکن", formula="فراخوانی‌های دارای توکن ورودی و خروجی ÷ پذیرش‌های مدل", unit="%", target=100,
         direction="gte", minimum=30, note="توکن نامشخص صفر فرض نمی‌شود؛ پذیرش الزاماً برداشت کیف پول نیست."),
    dict(key="provider_success", title="موفقیت تماس با مدل", formula="فراخوانی‌های بدون خطای provider ÷ پذیرش‌های مدل", unit="%", target=99,
         direction="gte", minimum=30, note="موفقیت ارتباط با provider است؛ درستی برداشت یا توصیه را اثبات نمی‌کند."),
    dict(key="intent_acceptance", title="پذیرش برداشت نیاز کاربر", formula="عبورهای موفق از intent_validation ÷ کل تلاش‌های این اعتبارسنجی", unit="%", target=99,
         direction="gte", minimum=30, note="پذیرش اعتبارسنج است، نه دقت زبان طبیعی. دقت مستقل با جواب مرجع eval سنجیده می‌شود."),
]
