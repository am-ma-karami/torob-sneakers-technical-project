# System verification — 2026-12-05 (Asia/Tehran)

Actual local catalog, stored vectors, local encoders, PostgreSQL retrieval, RAG,
HTTP/browser paths and budgeted Metis inference were exercised. Several real bugs
were repaired. **A passing full live release gate on the final code is not yet
established.** The last full run passed109/111; its two failures were then fixed
and passed three live repeats each. Never combine these into a111/111 claim.

Machine evidence: [system-verification-2026-12-05.json](system-verification-2026-12-05.json).
Protected admin evaluation history retains every run and its frozen source/gold hash.
HEAD5720f55 plus uncommitted changes; no commit/push/deployment in this task.

## Real data and retrieval

- PostgreSQL migration011, pgvector0.8.7;1167 shoes,27048 measurements,3845 variants,
  13127 offers. No canonical catalog/offer/vector edits, reimport or re-embedding.
- All2334 CLIP512D and1167 E5 384D vectors checked for finite/unit-normalized
  values, model configuration and current text hashes.1167 cached photo hashes
  matched embedding provenance. This does not fetch current remote photos.
- Nine independently recomputed vectors (three products × three modalities) matched
  stored vectors with cosine greater than.999. Tiny excursions above1 are floating
  point noise, not relevance probabilities. Cached pinned models only; no provider.
- Four real query-encoder/pgvector searches returned nine valid cards each with no
  degraded channel. Strict Nike<250g eligibility, named EVO SL top1, technical
  text-only and visual text/image routing were checked. No human relevance score.
- Actual three-product weight/foam RAG comparison: six numeric claims independently
  matched SQL values/units, and every mandatory fact/limitation was present.
- Read-only verifier duration17.40s. Reproduce with `make verify-retrieval` using
  existing cached assets/database; output defaults to ignored `.local/verification/retrieval.json`.
- Every1167 product detail and Iranian-offer endpoint was visited:2334 requests,
  all200 with correct IDs/market,28.12s, DNT1, isolated API database.

## Repairs and regressions

1. `backend/app/db/session.py`: driver timeout options overwrote URL `search_path`.
   Preserve trusted URL options and append the10s deadline. A real PostgreSQL driver
   test verifies exact current schema, fixture population and timeout together.
2. `services/search_intent.py`: inverse Persian weight wording was rejected despite
   correct extraction. A controlled full-span match accepts the qualitative light
   preference; unrelated height/width and opposite weight clauses still fail.
3. Literal but incomplete daily quote `روزانه` could reject valid jogging intent.
   Recover the full controlled same-message span, then independently check source,
   meaning and negation. Clothing/walking/negated running do not become jogging.
4. Preferred brand could become a hard filter. An explicitly source-quoted sole
   preferred brand is demoted only when retained in semantic retrieval. Mandatory
   brands stay mandatory, including a separate mandatory clause alongside the preferred
   quote. Prompt explicitly distinguishes preferred/required brands.
5. Subjective style compatibility could become an unsupported mandatory requirement.
   Prompt clarifies semantic treatment; a bounded same-message/style-only repair
   retains unknown or compound price/medical clauses. No guaranteed style claim.
6. `AdvisorWorkspace.tsx`: initial server greeting hid starter suggestions. Display
   them until the first user message, not only when the transcript is empty.
7. `frontend/e2e/admin.spec.ts`: synthetic shopper used hard-coded5173 despite isolated
   baseURL5174. It now inherits the configured target, supports separate synthetic
   credential/cleanup files and verifies real302 destinations without following them.
   Browser redirect hops can bypass route interception; no retailer navigation is
   needed to verify the gateway. Unique views/clicks/privacy semantics are unchanged.
8. `redesign.spec.ts`: exclude only the legitimate, exact unknown-quality disclosures
   from its old blanket placeholder check; keep digit and other placeholder assertions.

New `test_verification_regressions.py` includes reproductions and contrasting cases.
Provider clients, ranking coefficients, SQL eligibility and vector spaces unchanged.

## Gold, live results and budget

v6.3 contains252 cases:141 free,111 live. v6.2 and older suites remain immutable.
Five manually authored contrast guards were added. The hiking-size gold permits
explicit redundant hiking usage; category/size checks still apply and walking does
not pass. Evaluator v5-source-contracts is unchanged. No holdout relabeling or
independent human gold approval is claimed.

| Run | Cases/trials | Result | Calls | Gate |
| --- | --- | --- | --- | --- |
| fbbb5630 (v6.2 baseline) |111 |108 pass,1 fail,2 target errors |113 |fail |
|779e7d79 (diagnostic) |2 |1 pass,1 target error |2 |fail |
|73cd90b7 (focused) |3 |2 pass,1 target error |3 |fail |
|2061eec5 (daily repair) |2 |2 pass |2 |pass, subset only |
|231ba4da (full v6.3) |111 |109 pass,2 fail,0 errors |113 |fail |
|a7afdd57 (last two repairs) |6 |6 pass |6 |pass, two cases repeated3 times |

Full v6.3 failures were `v61_daily_style` and `v6_soft_brand_0`. Its exact case pass
rate was98.20%; macro quality99.46 is a different metric. It remains a failed
historical release gate. Last full p50/p95=2.125/4.247s; last focused2.304/2.597s.
These are per-eval trial times, not end-to-end website latency guarantees. The final
conservative guard preserving a separate mandatory-brand clause was added after the
six focused live trials and verified with unit/free evaluations; code hashes are
recorded separately. No fresh full live inference is claimed for that final guard.

Two explicit120-call authorizations: **239/240 calls**,798882 input tokens,
38118 output tokens, no unknown-token records; total recorded run time570.98s.
Estimated cost **USD0.040443469**, using the frozen public tariff observed2026-11-29
and reported cache usage. Actual Metis wallet debit/exchange conversion not verified.
Only controlled evaluator subprocesses used daily evaluation cap300 to accommodate
both budgets; per-run, global and per-operation limits remained. Main configuration
is unchanged. One unused call does not authorize another full evaluation.

## Checks and boundaries

`make check`: architecture/secrets/Ruff/mypy/ESLint/TypeScript/build passed;
662 backend tests (77.09s),44 frontend tests. The known Three.js chunk warning
remains. `make doctor-db`: configuration/current migration/catalog/vector extension
passed, no paid calls. Free evaluation45a33cea:141/141,0calls, gatepass;
p50/p95=13.70/444.71ms. Final browser run: **135/135 pass**, desktop/tablet/mobile,3.9min; no live provider
calls. An earlier134/135 run raced API startup and got one proxy500; after explicit
API and frontend-proxy readiness preflight, the unchanged suite passed in full.
Main finder/product browser smoke:200, no JavaScript errors/horizontal overflow.

Browser services used a fresh random schema containing only canonical data copies,
synthetic admin/visitor records, no provider key, and a startup `current_schema()`
assertion. The initial attempt exposed the connection-options bug and reached the
public schema; it was stopped and **not counted as isolated evidence**. Catalog,
offers and vectors were untouched; anonymous session/throttle side effects may
remain, so no blanket zero-write claim is made. Do not delete unidentified sessions.
Only the exact temporary test schema and synthetic credentials are removed afterward.

Current retailer stock/prices, independently judged recommendation relevance,
production Docker/Nginx/TLS/runtime role/restore/load and actual wallet debits remain
outside this verification. Final code still needs a newly authorized complete live
evaluation before claiming a passing full release gate.

Cleanup complete: exact temporary schema/synthetic credential files removed; test
services5174/8001 stopped. Main5173/8000 remain running with the normal evaluation
worker restored and no pending live run. No commit/push performed.
