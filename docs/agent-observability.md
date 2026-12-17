# Agent observability and manually specified evaluation contracts

Implemented locally on 2026-12-04. Open `/admin?section=observability` after admin
sign-in. No paid inference runs on page load or when running the metric contracts.
The existing model evaluation panel remains `/admin?section=evals`.

## What the presentation demonstrates

A real search/advisor request receives a server-generated trace ID. Nested stage
spans show graph interpretation/merge/decision/recommendation, SQL/retrieval/ranking,
LLM calls, context creation and output validation where those components execute.
Provider usage, outcome, error category and safe decision counts are associated with
that trace. A deferred explanation uses the original server-owned job payload to
link its new trace to the originating request. Repeated polls retain ownership and
idempotency protections and never repeat completed paid work.

The admin can filter 1/24/168 hours, operation and outcome, page through requests,
inspect a span waterfall and approved event attributes, and follow parent/child
links. Eval results link to their case trace. Those traces are tagged `evaluation`
and **excluded from public traffic KPIs**. A separate, clearly labelled synthetic
preview never writes to the trace table and never contributes to real metrics.
There is no invented visitor traffic or model-quality measurement.

## Standards and the meaning of the numbers

The metric selection follows [Google SRE's four golden signals](https://sre.google/sre-book/monitoring-distributed-systems/):
latency (p50/p95), traffic (root requests/second), errors (HTTP/provider/validation/
fallback outcomes) and saturation (admission rejection as a **proxy**, not CPU,
queue-depth or full infrastructure saturation). The distinction between an observed
SLI and a chosen SLO follows [Implementing SLOs](https://sre.google/workbook/implementing-slos/).
The numerical targets below are **initial RAD engineering policy**, not thresholds
mandated by either reference, an SLA, statistical significance or proof of quality.

Metric version: `rad-observability-v2`. Policy: `rad-sli-policy-v2`. Ratios return
both integer numerator/denominator and percentage; a zero denominator returns null,
not 0% or 100%. The initial minimum of 30 samples is a display caution, not a
confidence interval. Small samples remain visible but have no green/red SLO verdict.
Alert comparisons use exact integer counts, not rounded percentages. Count percentages are rounded to four decimals; latency uses linear interpolation
between ordered samples. Successful-response latency excludes failed HTTP responses;
search, advisor and explanation are separate groups. Cancelled requests are excluded
from availability and completed-response latency, including cancellation after headers.
A cancellation before headers has telemetry status0 (no HTTP response sent), not an
invented500. Spans and provider attempts distinguish cancellation from success/error.
This does not guarantee that an underlying synchronous provider call stops or is
unbilled; absent usage remains unknown. Explanation HTTP latency
includes cached polls; use `rag_answer` for actual generation work. **TTFT is not
measured**, because this API does not stream model tokens.

| KPI | Numerator / denominator | Initial target | Interpretation / limitation |
| --- | --- | --- | --- |
| Technical availability | 2xx/3xx roots / (2xx/3xx + 5xx roots) | ≥99%, n≥30 | Roots are search/advisor POSTs; 4xx/cancellation separate; 200 fallback is available, not correct |
| Retrieval yield | searches with ≥1 returned shoe / completed eligible searches | No universal target | A correct hard filter can legitimately have no match |
| RAG validation acceptance | successful `response_validation` spans / all those spans | ≥99%, n≥30 | Validator acceptance, not independent human grounding accuracy |
| RAG fallback | fallback outcomes / RAG response outcomes | ≤5%, n≥30 | No RAG executions means unknown, not zero failure |
| Admission rejection | denied admissions / (admitted + denied attempts) | ≤5%, n≥30 | Operation/concurrency/quota caps; admitted does not imply billing |
| Recorded trace integrity | recorded traces without truncation/running spans / recorded traces | 100%, n≥30 | Not trace coverage across all traffic; missing writes tracked separately |
| Token reporting coverage | admissions with valid input AND output usage / admissions | 100%, n≥30 | Unknown usage never becomes zero tokens |
| Provider success | admitted calls whose provider status is `ok` / admissions | ≥99%, n≥30 | Transport/provider success, not recommendation quality |
| Intent validation acceptance | successful `intent_validation` spans / all those spans | ≥99%, n≥30 | A proxy for extraction problems, not the model's true language accuracy |

Additional agent signals: outcome distribution, mean/p95 graph node executions per
advisor request with an actual graph, provider admissions, per-request timings,
model/prompt/code fingerprints and safe phase/action/active-requirement counts.
Internal `llm_structured` spans are not counted as graph nodes. No judge infers
user satisfaction, task success or shoe suitability from an HTTP status or node count.
Those require labelled evals or independent user feedback.

All metrics use the selected window/filter, independently of the visible table page.
The default scope matches runtime code, model, prompt hash and exact model options.
Changing a model/config without code changes cannot silently mix populations. An
explicit all-versions option includes historical traces with a visible aggregation
warning. The runtime fingerprint is initialized at startup, before serving traffic.
Stage diagnostics group each stage independently, show completed-duration p50/p95
(including failures/cancellations), counts, missing timings, unfinished spans and
error categories, with a representative trace (prefer error). They do not add
nested parent/child times or claim that the observed error stage proves root cause.
At >5000 traces, the panel refuses to publish a subset aggregate and asks for a
smaller window/filter. Public-request rates exclude explanation polling and evals.
The panel's persistence attempt/stored/failure counters are **this process since
restart**, not cluster-wide coverage. This is a local presentation deployment, not
an external monitoring stack with alerts or production SLO certification.

Costs reuse the versioned public Metis tariff snapshot, displaying its source and
observation time. Missing usage/model tariff produces unknown total, never a fake
zero. Cached-token assumptions are counted. The amount is an estimate in the tariff
currency, **not an observed wallet debit or invented toman exchange conversion**.
Small charges retain up to ten decimal places.

## Two separate evaluation questions

1. **Are the observability calculations themselves correct?** The new
   `backend/app/content/observability/contracts-v2.json` extends the unchanged v1
   file with27 new cases: **67 manually specified input → expected-output contracts**, with a rationale for each case.
   Inputs, expected numbers/nulls and privacy expectations were explicitly authored
   before execution. They are not learned from the observed result or auto-labelled
   by a model. The admin can inspect both sides, run the deterministic grader, see
   actual output per criterion and retain immutable historical snapshots/hashes.
   A score of 100 means these67 telemetry contracts passed, **not model accuracy**.
2. **Does the shoe advisor understand and recommend correctly?** Current suite
   definitions are generated in [eval-current.md](eval-current.md); the v6.1 suite
   at this panel's December4 delivery had227 cases (116 free/111 live). Those
   historical results/gold are retained. The [latest verification](verification-2026-12-17.md)
   does not establish a fresh full live-model pass. The model-quality card accepts
   only the latest full, all-target,
   all-profile run with exactly the selected case IDs and completed coverage. A
   focused pass cannot hide a full failure; a newer incomplete full run supersedes
   the older full success. Code, evaluator, suite, model, options, prompt, score
   version and corpus must match for it to be labelled current. Otherwise it is
   visibly unverified/historical. Different runs' scores are never pooled.

### Manual audit record and boundaries

Engineering review inspected all 227 existing case inputs/expected contracts,
including numeric inclusive/exclusive boundaries, unit conversion, negation, brand/
category identity, colloquial Persian, daily use, purchase size, multi-turn retention,
ordinal/name references, stale snapshots, unsupported/medical claims and provider/
context failure. The original40 telemetry contracts independently cover missing data,
4xx vs5xx denominators, polling, legitimate no-match, RAG fallback/validation,
admission denials, missing/boolean/negative usage, percentile arithmetic, trace
truncation, privacy filtering, provider success/failure, intent acceptance and graph
step distribution. The27 additional v2 cases cover cancellation, independent
stage timing/error populations, exact threshold boundaries, low samples, incomplete
windows, collector scope, rounding and a fully healthy synthetic window. Negative-control software tests deliberately give wrong expected
values or missing paths and require failure. Empty/unscored/duplicate gold cannot pass.

**These are engineering-authored synthetic contracts reviewed by Codex, not an
independent human-labelled shoe relevance dataset.** Existing review status remains
`needs_human_review`; the new contracts explicitly say independent human review is
pending. No blanket accuracy guarantee is justified. Semantic aliases can have more
than one reasonable interpretation; disputed labels should receive independent
review and a versioned rubric change, not be relaxed until a model passes.

Some existing shoe expectations are static manually specified semantic contracts;
others intentionally declare an independent SQL population or source-fact rule.
Those freeze a DB reference at run creation, rather than hand-copying a measurement
that will become stale as the catalog changes. That automated **reference freezing**
is different from generating gold from the system answer. Grounding and SQL tests
are not all static human-written product IDs/weights. No LLM judge was added to the
67 arithmetic/privacy/lifecycle/policy contracts: deterministic judging is appropriate here. Subjective
relevance remains a separate evaluation/review problem.

For a new experiment: restart after code/config changes, run the free contracts,
then choose a full live model run in the existing eval panel with an explicit cap
if measuring current model quality. Inspect failures, coverage and family metrics
before interpreting the score. No paid calls are authorized implicitly by this doc.

## Implementation map

| Responsibility | Files |
| --- | --- |
| Correlation, bounded nested spans, safe attributes, response sink | `backend/app/core/observability.py` |
| Admission/usage, job lineage, graph/search/RAG outcomes | `services/{ai_runtime,ai_jobs,advisor,recommendations,rag_generation}.py` |
| Protected routes and explicit CSRF for contract execution | `backend/app/api/observability.py` |
| Independent DB sink, version-compatible model scores, synthetic preview | `backend/app/services/observability.py` |
| Definitions, populations, arithmetic, missing-data semantics | `backend/app/services/observability_metrics.py` |
| Handwritten gold, deterministic comparison and frozen runs | `backend/app/content/observability/contracts-v{1,2}.json`, `services/observability_checks.py` |
| Indexed trace storage and immutable check snapshots | `models/observability.py`, `repositories/observability.py`, migration010 |
| Expiry cleanup | `backend/app/services/ai_maintenance.py` |
| Eval case tracing/link | `backend/app/evaluations/targets.py`, `frontend/src/components/admin/Evaluations.tsx` |
| Admin UI | `frontend/src/components/admin/{Observability.tsx,ObservabilityDiagnostics.tsx,observability.css}`, `lib/observability.ts`, `pages/Admin.tsx` |
| Tests | `backend/tests/test_observability*.py`, `frontend/e2e/observability.spec.ts` |

Persistence uses a dedicated small PG pool (2 slots, no overflow, 250ms pool wait,
2s connection timeout, 200ms lock /750ms statement timeout). The sink is fail-open,
independent of the request's business transaction, and runs after response delivery.
Each trace has at most128 spans/128 events and100KB serialized content; drops are
explicit. No raw messages/prompts/model output, cookies, visitor IDs or private
chain-of-thought are stored. Only allowlisted primitive decision/usage attributes
are captured. Exceptions store a static uppercase code or exception class, never
its message. `AI_OBSERVABILITY_ENABLED=false` disables persistent collection;
`AI_DIAGNOSTICS_ENABLED=false` independently disables stdout diagnostics.
Default retention7 days (configurable1–30), expiry hidden on read and cleaned by the
existing scheduled bounded job. Historical evaluation records remain preserved.

This implementation provides local hierarchical spans and correlation IDs. It does
**not** install the OpenTelemetry SDK, emit OTLP, propagate arbitrary client
traceparents, or enable LangSmith/Langfuse. No external trace service receives data.
Before production, measure storage/CPU/latency overhead and capacity at real load,
calibrate SLOs with traffic, and add independent ingress/write health monitoring and
alerting. Current process counters alone cannot detect an entirely dead collector.

## In-panel assessment policy

See [the staged plan and evidence gates](observability-roadmap.md). The panel evaluates
8 ratio targets,3 operation latency targets and1 process-local persistence check.
Verdicts are `breach`, `ok`, `insufficient_data` or `unavailable`. Overall attention
requires at least1 actual breach; otherwise insufficient data remains unknown, and
only a completely measured in-target set becomes overall `ok`. These are policy
verdicts, **not an observability score pretending to be recommendation accuracy**.
Persistence failures require only1 sample and explicitly cover this process since
restart, independent of the selected traffic window. Other sample minima stay30.
More than5000 rows suppresses window-based verdicts. There is no outgoing alert,
webhook, continuous external monitoring or incident acknowledgement database.

The grader records calculation exceptions as failed cases with exception class only,
so a broken calculation cannot earn a pass or discard the rest of the run. Baseline
v1 labels and historical snapshots remain intact; v2 includes their baseline hash.
Independent human gold review and fresh budgeted live-model verification remain pending.
