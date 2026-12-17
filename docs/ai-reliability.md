# Five-stage reliability delivery (2026-11-28–29)

> Dated delivery checkpoint, not a current release certificate. Current architecture,
> bounded-agent behavior and development workflow: [agentic engineering](agentic-engineering.md).
> Current counts: [generated eval reference](eval-current.md). Latest recorded local
> results and open live-model/human/deployment gates: [verification](verification-2026-12-17.md).

Local verification completed2026-11-29 (Asia/Tehran).

This extends the existing FastAPI/SQLAlchemy/PostgreSQL, LangGraph and React app.
It does not authorize a commit or push. See `MEMORY.md` for the current checkpoint.

## 1. Correctness

The audit regressions initially failed all10 cases. `test_reliability.py` now covers
scoped interval conflict resolution, source-quote meaning/direction/negation,
mandatory medical-clause preservation, first/third references, pending attribute
clarification, full previous result snapshots, changed preference text, validated
state and failed SQL/context isolation. Final state is Pydantic schema3; public
reference order must match its own saved result. Current measurements and historical
scores are distinguished. Snapshot explanations and scores are recomputed against
source hashes before reuse. Missing/changed historical evidence produces a limitation,
not a fabricated historical fact. Unknown stock, size and medical suitability stay unknown.

## 2. Retrieval and ranking

`benchmark_retrieval.py --expanded` ran112 synthetic cases against1167 actual products:
40 family groups, one partial-name and one typo case each,20 development/20 held-out
families, plus32 bilingual reference/proxy/unjudged cases. No family was tuned on the
held-out group. Labels are exact identity or explicitly measured thresholds, **not
human relevance or fit judgments**. All methods use identical SQL eligibility masks;
observed hard-filter violations:0.

| Method | Held-out MRR@9 | Technical proxy NDCG@9 |
| --- | ---: | ---: |
| Original CLIP ranking | .2458 | .3984 |
| CLIP compact representation | .2034 | .3493 |
| CLIP with current gated lexical matching | .7937 | .3984 |
| E5 multilingual text | .9300 | .4776 |
| E5 plus lexical matching | .9750 | .3634 |

These results support separating text and image encoders. They do not justify a
claim of human recommendation accuracy. Lexical boosts help names but hurt technical
proxies; keep the existing name gate. Query embedding means were about23ms CLIP and
12ms E5 on the experiment's CPU; these exclude model loading, translation, SQL and
HTTP. `ranking_ms` in the experiment measures sorting/masking, not full retrieval.
The public [expanded report](retrieval-benchmark-expanded.json) preserves actual cases, labels and observations.

Production text path: pinned `intfloat/multilingual-e5-small`, revision
`614241f622f53c4eeff9890bdc4f31cfecc418b3`,384 dimensions, masked-mean/L2 pooling,
`query: `/`passage: ` prefixes, compact identity/activity/terrain/foam/plate and nine
technical metrics with their original units and measurement origins. Local weights
are FP16 with float32 pooling; the original benchmark used FP32 and an earlier
compact recipe, so its exact scores are not claims about the deployed recipe.
`app.embeddings.text` plans by default; `--prepare-model` explicitly downloads
checksum-verified public pinned weights; `--apply` incrementally updates only stale
or missing text vectors. Existing512-dimensional CLIP vectors are untouched.
Migration008 adds an independent384-dimensional table and permits its model descriptor.
An unavailable E5 encoder falls back explicitly to existing CLIP; a failed optional
CLIP channel cannot discard successful multilingual text retrieval.

`recommendation_scoring.retrieval_focus` is deterministic: technical needs/preferences
use text1/image0; explicit appearance-only requests text.25/image.75; general requests
text.8/image.2. Mixed technical/visual requests use technical weights. SQL still owns
mandatory criteria. Match Score remains the existing engineering heuristic, never a
probability; missing measurements retain their denominator/unknown state.

## 3. Fast delivery and one provider adapter

`llm.structured` is the only ChatOpenAI constructor/paid-call adapter. It owns model
options,15s timeout,0 retries, tracing off, Pydantic JSON parsing,48k-character payload
budget and real provider token metadata. No frontend keys. Intent caches and both
local query vector caches are bounded128 entries.

Both search APIs accept opt-in `defer_explanation`; the browser enables it. Retrieval
returns cards plus a server-owned explanation job before generation. Separate POST
`/api/search/explanation/{uuid}` or `/api/advisor/explanation/{uuid}` claims the job
in a short transaction. HttpOnly SameSite cookies prove ownership; IDs alone cannot
read another conversation. Jobs expire in1h, completed results are cached, running
jobs are polled at most30 times by the UI. A crashed/expired running job never
silently repeats a potentially charged call. Explanation failure preserves cards.
Job completion does not overwrite conversation state or version, avoiding stale
background writes. New turns clear the displayed pending explanation ID.

Measurements/comparisons/why-not answers use deterministic verified evidence directly;
no generation call is needed. Routing can still use one bounded model call.
The UI retains the existing three modes, RTL, Latin digits and comparison cards.

## 4. Evaluation

`evaluate_ai.py --live` is explicit and bounded to8 calls per run. It exercises actual
Metis/Luna extraction, size handling, inclusive/exclusive Persian bounds, soft needs,
SQL-backed recommendations, constraint-preserving refinements and first/third
comparison against actual products. `ai-live-evaluation.json` records observed token
usage/timing and failures. No token price is inferred. An earlier attempt made5 calls
then aborted because the new schema had not yet been applied; it is not counted as
an end-to-end successful run. A harness bug treated omitted false boundary flags as
missing; false omission is the defined `HardFilters.active()` representation and the
assertion has been corrected without an additional provider request.

Repeatable pytest tests mock the provider. Browser tests separately verify cards
and comparison while explanations are slow/unavailable. These are distinct from
real-provider evaluation. Human relevance judgments and public deployment latency
remain future measurement, not fabricated benchmark results.

## 5. Production controls and operations

Migration007 adds expiring jobs, atomic budgets, privacy-safe AI metrics and observed
image versions. A turn commits its operation claim before graph/model work, then
checks version/lease/expiry before publication. NOWAIT locks reject simultaneous
turns; request IDs/digests remain idempotent, and failed/uncertain same IDs do not
silently rebill. Production HTTP provider calls end clean read transactions before
network waits; pending database writes are rejected, never implicitly committed.

Budget defaults count actual provider attempts:12/minute/peer,100/day/peer,
2000/day/global, atomically shared in PostgreSQL. Rejected multi-counter reservations
roll back completely. Cache hits do not consume provider budget. There are2 concurrent
provider slots per worker; daily quotas are shared across workers.429 responses are
explicit; RAG can instead return a deterministic explanation with valid cards.
Production requires a private32-character `AI_HASH_SECRET` shared by workers. Peer
addresses are HMACed and counters expire. Arbitrary forwarded headers are ignored.
Compose nginx overwrites a private `X-Rad-Proxy-Key` and `X-Real-IP`; only a constant-time
match against a separate32–128-character URL-safe `AI_PROXY_SECRET` allows the validated
IP header to identify peers. The secret stays inside the proxy/backend network and
is never sent to the browser. The frontend nginx template is rendered at container
startup. Docker/nginx binaries are unavailable on this workstation, so actual image
build/template startup is not verified here; backend spoofing regressions are tested.

`/api/admin/analytics/ai` requires the existing admin session and aggregates24h calls,
status, purpose/model, p50/p95 and actual input/output tokens. Raw prompts, responses,
cookies, sessions, addresses and visitor IDs are not in metrics. Retention is30days.

A background lifecycle task runs bounded cleanup every300s (configurable), with a
PostgreSQL advisory transaction lock and SKIP LOCKED batches. Expired conversations,
jobs, budgets and old metrics are removed independently of incoming traffic.
`AI_IMAGE_REFRESH_BATCH` defaults0: operators can enable bounded canonical CDN photo
checks per run. No downloads occur at startup. Observed byte hashes invalidate old
image vectors even when the URL is unchanged, including similar-shoe anchors. Run
existing `python -m app.embeddings --apply --refresh-images` to regenerate changed
CLIP image vectors; HTTP requests never re-embed catalog images. Unobserved images
retain legacy URL validation; do not call them freshly byte-verified.

`test_ai_delivery.py` runs100 concurrent budget reservations plus100 ASGI requests
with8 in flight, independent DB sessions and a mocked provider. It verifies exactly
one successful simultaneous advisor turn,19 conflict responses and80 successful
manual searches. `ai-load-evaluation.json` has actual p50/p95 observations. This is
an isolated four-product regression/load test, **not production capacity measurement**.

## Operator commands

```sh
.venv/bin/alembic upgrade head
PYTHONPATH=backend .venv/bin/python -m app.embeddings.text --prepare-model
PYTHONPATH=backend .venv/bin/python -m app.embeddings.text --apply
.venv/bin/pytest backend/tests -q
AI_LOAD_REPORT=docs/ai-load-evaluation.json .venv/bin/pytest backend/tests/test_ai_delivery.py -q
PYTHONPATH=backend .venv/bin/python scripts/evaluate_ai.py --live
```

Heavy embedding packages remain optional worker requirements already pinned by the
project. A new environment must prepare both the appropriate local model and vectors;
Git intentionally excludes downloaded weights, private datasets and `.local` caches.

## Final local verification

- Backend:254 passed,3 existing Alembic deprecation warnings. Final command used
  `--basetemp=/private/tmp/rad-ai-final-20261129 --capture=sys` after transient ENOSPC
  fixture-setup errors in two earlier final attempts; those attempts are not passes.
- Frontend:32 Vitest tests; build, TypeScript and ESLint passed. Existing Three.js
  chunk-size warning remains.2 deferred desktop/mobile browser cases and6 existing
  category/manual/error/draft regressions passed.
- Ruff, mypy78 modules, compileall, dependency consistency and whitespace checks passed.
- E5 worker wrote1167 vectors, then wrote0/skipped1167. Source hashes fresh for all;
  existing2334 CLIP vectors retained; max passage260 tokens,0 truncations. Original/local
  tokenizer equality checked on6 Persian/English cases; pinned local CLIP path avoids
  accidental Hub metadata requests. [Deployed-recipe smoke](text-retrieval-smoke.json).
- [Real HTTP smoke](ai-http-smoke.json):9 valid cards,0 violations;10.115s cold cards
  and10.431s explanation independently; explanation LLM-validated and repeated job cached.
  Two actual attempts/token records observed in the protected aggregation service.
- One real canonical-photo refresh succeeded. No entire-catalog byte-freshness claim.
- Fresh Git fetch:0 ahead/behind at b4dba65. No commit/push; unrelated staging preserved.

The production image/template build and human relevance assessment remain explicitly
unverified external checks. There is no public-deployment or production-capacity claim.

Final restarted API health/readiness and local `/finder` returned HTTP200; latest frontend build also passed.
