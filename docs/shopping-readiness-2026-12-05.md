# Guided shopping and verification — 2026-12-05

This is the current incremental delivery record. The earlier
[system verification](system-verification-2026-12-05.md) remains historical evidence;
its failed full runs and focused repairs are not rewritten as full passes.

## Incremental goals and implementation

| Step | Goal / acceptance condition | Delivered implementation |
| --- | --- | --- |
| 1 | Reproduce the user's walking/Nike/cheap/durable failure without weakening exact requirements | `search_intent.py` recognizes qualitative affordability, lifespan and explicitly preferred brands; medical/numeric/mandatory clauses remain protected. New manually declared normalized-output and live golds preserve the exact user example. |
| 2 | Reach useful candidates with at most 3 clarifications | HTTP advisor sessions enable guided mode. `advisor_guidance.py`, typed state and `advisor_graph.py` count questions, search automatically when needs are usable, preserve unknowns, recover only positive literal evidence after a provider failure, and retain valid cards when generation fails. Legacy service/eval confirmation contracts remain separate. |
| 3 | Use bounded native tools without giving the model authority over SQL or product IDs | `CatalogSearchTool` is the single read-only planning schema through LangChain function calling. The server validates its arguments and executes SQL, embeddings, ranking and evidence tools in the existing LangGraph. No arbitrary URL, SQL, shell, purchase or mutation tool. |
| 4 | Explain actual buying prices and quality evidence separately | Dated domestic snapshots annotate cards. Affordable requests use a price/Match Score Pareto order **within the retrieved 9**, preserving every ID and score. Store panels show seller claims/country and an independent observed foreign-price comparison; optional price inference requires an explicit click. |
| 5 | Make data and eval limitations visible in admin | Dataset health reports valid/missing/review-needed measurements by provenance/unit, overlapping category coverage and a 20-item source research queue. Eval dataset card shows gold/criteria examples, families and pending independent review. Exact output checks replace acceptance-only checks in added intent guards. |

Provider compatibility was tested, not assumed: Metis rejected gpt-6-luna native
functions with `reasoning_effort=low` on Chat Completions. Only native tool planning
now uses `none`; other purposes retain `low`. The shared adapter still owns timeout,
no automatic retries, quotas, output bounds, usage and prompt fingerprints. Three
initial failed calls and one diagnostic call are retained in the evaluation history.
Three corrected trials of the user's exact example passed before the full run.

The native function returns a validated plan; it is **not** unrestricted autonomous
execution. The graph remains bounded (recursion8, provider admissions4/operation,
24 total user turns). Max3 applies to advisor clarification questions, not a promise
that every medical/stock/ambiguous request can be truthfully satisfied in 3 turns.
After the question budget, unknown requirements remain visible and are never silently
accepted. Broad suggestions are possible when only activity is missing.

## Price and authenticity contract

`services/price_comparison.py` compares actual same-canonical-model, same mapped
variant offers. It requires reviewed direct-product identity, positive finite prices,
in-stock non-future/unexpired observations no older than24h and fresh sourced FX.
It takes one median per retailer, then the median across at least3 distinct retailer
IDs; excessive MAD/median (>0.35) abstains. Distinct IDs do not prove separate legal
ownership. Thresholds0.5/1.5 are **uncalibrated discrepancy signals**, not authenticity
probabilities; shipping/import tax and cross-size/color differences may explain gaps.
Unmapped model-level listings do not establish an exact size/color match.

Seller original/master/high-copy/country claims retain their quoted product-specific
source/time. Statistical context is displayed even when a seller made a claim.
Optional paid inference is also available on explicit request for a declared listing;
it cannot overwrite that claim. Missing current comparisons abstain before billing.
Historical MSRP alone cannot fund a hypothesis and is never called today's market
price. No price-based country or confidence percentage is generated. A low price
cannot reliably distinguish master from high-copy or certify the original.

There is no independently authenticated dataset of replica tiers. Therefore this
implementation intentionally does **not** present a trained quality classifier or
claim measured authenticity accuracy. A defensible next step is a product/edition/
condition-matched, independently reviewed buying dataset with actual tier labels,
followed by held-out calibration and error-cost analysis. More LLM calls alone do
not create that ground truth.

## Eval dataset card and manual gold

Default `shoe-v6.6.json`: **274 cases =162 free contracts +112 live cases**;
maximum predicted121 provider calls for a full live repetition. Earlier gold and
consumed splits are preserved; the new version is not a new unseen holdout.
Evaluator: `rad-evaluator-v6-outcome-contracts`; score: `task-family-exact-v3`.
Every case has explicit expected output and criterion IDs. New additions include
normalized interpretation, exact retained unsupported clauses, the user's full
shopping sentence, a3-question cap and time/FX/source-count price edge cases.

Examples of predeclared outcomes:

- Walking + preferably Nike + cheap + long life: walking category, durability high,
  no mandatory Nike filter, no unsupported qualitative-price error, retained Nike
  semantic preference. It does not claim a warranty or make up a budget.
- Mandatory numeric/medical restrictions remain unresolved when the catalog cannot
  establish them. A low price or failed provider never authorizes dropping them.
- Missing FX, fewer than3 comparable foreign retailers or expiry at the current
  instant: insufficient price context, no authenticity tier/country inferred.
- After3 clarification questions: no fourth question; existing needs remain intact.

Gold pairs were written explicitly in source fixtures/JSON, not produced from the
system output. Independent human review is still pending; admin says so. Current
structured fields, IDs and whitelisted factual claims use deterministic judges **on
real model outputs**, not just mocks. Subjective fit, visual relevance, helpfulness
and real buyer satisfaction are not covered by an accuracy claim. An LLM judge for
those dimensions would need separately authored rubrics, blind human labels,
calibration, disagreements and its own budget. Outcome-based grading follows the
[agent-evaluation guidance](https://www.anthropic.com/research/demystifying-evals-for-ai-agents);
data limits follow the [dataset documentation approach](https://arxiv.org/abs/1803.09010).

Read the acceptance gate and exact case success alongside the macro score. One
target timeout or failing family keeps a full run red. A successful focused rerun
cannot turn an earlier full run green. Traces, errors, skipped cases, token unknowns
and historical source fingerprints remain available in protected admin.

## Fresh verification and delivery status

Latest full live v6.5 (`c9d61867`): **111/112 pass, gate FAIL**,114 calls;
the user's example omitted walking eligibility. v6.6 adds controlled literal-activity
recovery and one additional immutable gold, including negative/soft/mixed-use tests.
Final focused v6.6 (`a9a45e50`) passed12/12 trials (4 cases ×3); **a full v6.6 live
pass is unverified**. Do not combine these into112/112. Earlier full v6.5
(`21315476`) had110/112, including a15s timeout and extra hiking usage; focused
repairs and the later full run are recorded separately.

Final free eval (`55e7f1f8`):162/162,0 calls,gatepass,p50/p95=10.66/368.36ms.
`make check`:690 backend tests/66.42s,47 frontend tests; architecture/secrets,
Ruff/mypy/ESLint/TypeScript/build passed. A prior check failed on two test counters
following the added gold; counters were updated and the entire check rerun.

Actual HTTP Metis smoke:200,9 cards,walking eligibility retained,Nike preferred,
durability high,no question;18.16s,2 provider calls. No fresh prices were present
in those cards **before** the subsequent walking-source refresh. This is measured
end-to-end latency, not a claim that the advisor is fast enough.

Paid task total: **258/280 authorized calls** (160 +120),888264 known input /
40977 known output tokens. Five failed/timed-out calls have unknown usage. Known
public-tariff subtotalUSD0.0488262885; total cost/wallet debit unknown. Error usage is
not zero. Controlled evaluator subprocesses temporarily used a500/day evaluation
limit for this already-budgeted task; `.env` and normal main-server limits were not
changed. No unused budget authorizes an automatic future run.


The adjacent [machine receipt](shopping-readiness-2026-12-05.json) records final
run IDs, actual counts, timing, budget usage and limitations. Private raw HTML,
credentials, diagnostic provider text, traces and synthetic browser artifacts stay
under ignored `.local/revalidation/`.

- Real stored-vector verification:1167 products,2334CLIP512D +1167E5 384D,
  1167 cached image hashes,9 recomputed cosine agreements >0.999,4 real encoder/
  pgvector searches and6 SQL-grounded claims;0 errors,12.35s,0 paid calls/no vector writes.
- Fresh isolated browser suite:135/135 across desktop/tablet/mobile,4.0min.
  Unmocked guided browser request used the real catalog with no provider key:
  HTTP200,9 cards with shopping evidence,no extra confirmation/question,no JS error.
- Every product detail and Iranian offer route:2334 requests,1167 identities,
  0 errors,20.82s on an isolated catalog-only schema.
- The independent observability pool now preserves configured schema isolation
  while enforcing750ms statement/200ms lock deadlines; a real-driver regression
  checks the fixture population and deadlines. A catalog UI test now waits for
  the fetch, rather than assuming a URL render means React Query already dispatched it.

Final browser rerun on current code:135/135 pass,4.0min,0 paid calls. An intermediate
132pass/3selector failures occurred because declared and unknown offers now both have
price-guess buttons. The test was scoped to the intended row and additionally checks
both buttons, one explicit call and preservation of seller quality/country; the full
135 were rerun. Main8000/5173 remain available. Only task-owned isolated servers,
temporary schema and synthetic credentials were removed; durable evaluations remain.

## Dataset research and next measurable goals

Baseline1167 canonical models /13127 offers /928 Iranian links /379 linked models;
788 models have no approved Iranian URL. A link is not stock or a fresh price.
The admin research queue distinguishes refreshing existing sources from finding
new sources. Exact identities, immutable observations, source ownership and unknown
values remain authoritative; embeddings and canonical measurements were not replaced.

Six missing-coverage Allsport product pages were fetched successfully but were
out of stock. They were not added as in-stock buying choices. A Katoniify990v4
candidate contains a contradictory v6 description; it stays pending. Import-to-order
sites, edition mismatches and search snippets without a verified product/stock page
were excluded. Failed access does not prove a model is unavailable in Iran.

Three initial existing RedKicks exact product pages were reviewed (EVO SL/KI9159,
Boston12/JI4472,Zion4/FB1802-400). The first two explicitly mark every listed size
out of stock; fresh prices are37,990,000 and21,390,000 toman. Their product-specific
seller-originality statements are source claims, not certificates. Mixed Zion4 size
availability is not promoted to universal availability. Ten additional existing walking listings were then checked by exact heading/SKU:
Cloudtilt, Motiva, Cloudnova2, Transport and Cloud5. One Cloudtilt SKU was explicitly
in stock at38,990,000 toman; nine were explicitly out of stock. In total12 price/
stock snapshots and13 product-specific seller statements were appended/updated,
preserving all13127 offer keys and all old observations. Public API checks matched
all12 refreshed prices, statuses and seller claims. Fresh eligible domestic-model
coverage moved31→32; linked-model coverage remained379. These counts describe the
recorded snapshot, not universal live stock.

Next data goals, in order: (1) increase fresh exact-identity Iranian buying snapshots
with source/time/price/stock evidence; (2) acquire matching fresh foreign reference
prices and usable FX; (3) independently label replica tiers and uncertainty; (4)
collect human relevance/comfort/visual judgments and a new genuinely unseen split.
Measure actual freshness, usable-price coverage and calibration, not scraped URL count.

## AI engineering choices for a presentation

Already useful and implemented: bounded native tool planning, typed conversation
state, local literal recovery, SQL eligibility, separate E5/CLIP roles, source-scoped
RAG and claim validation, snapshot integrity, reproducible golds, cost admission,
versioned traces/KPIs and explicit data cards. These improve a shopping decision.
[LangGraph's state/error guidance](https://docs.langchain.com/oss/python/langgraph/thinking-in-graph-api)
is consistent with keeping deterministic operations under server control.

High-value next experiments are label-driven reranking/calibration, human-reviewed
visual relevance, source refresh scheduling and streaming/deferred explanations
with measured time-to-first-useful-result. GraphRAG, extra agents, a second vector
database or an external tracing vendor are not required to fix sparse prices or
uncalibrated authenticity claims. Add them only after a measured bottleneck.
Actual containers/TLS/restricted runtime DB roles/restore/load testing remain
separate production prerequisites; local tests do not certify a public deployment.
