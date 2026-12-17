# RAD evaluation experiments

The authoritative current version and counts are generated from the runtime dataset
selector in [current eval reference](eval-current.md). CI checks this file for drift.
Older version results below are historical evidence, not current release gates.

The protected admin module is `/admin?section=evals`.
This is a task-specific evaluation harness around the existing SQL/retrieval,
LangChain and LangGraph implementation. It does not add another model framework.

Historical v6 measurements (preserved): [language validation2026-12-02](eval-language-validation-2026-12-02.json):108/108 free contracts; full actual-model104/110,6 target errors, macro99.14, gate fail. This is a failing baseline, not a release approval.

Historical v6.1 free contracts116/116 pass. [Daily-use repair evidence](advisor-daily-validation-2026-12-02.json) records focused real-model checks only; no complete v6.1 live baseline is claimed.

## Observability and metric validation

The [agent observability panel](agent-observability.md) links case traces and shows
version-compatible full-suite model evaluation separately from67 manually authored
telemetry arithmetic/privacy contracts. A telemetry-contract score is never model
accuracy. Source/reference freezing and pending independent human review are explicit.

## Operating policy

Automatic evaluations are **contract-only and send no provider requests**. A live
Metis run must be started by an authenticated admin using the panel's live mode
and an explicit limit of 1–160 provider admissions. The panel defaults to the live
regression suite; case/call counts are calculated from the selected version in the panel. Exact current full-run counts and maximum admissions are in [the generated reference](eval-current.md). The live smoke
suite has 8 cases and a maximum prediction of 10 calls. Repetitions are 1–3; the
budget applies to the entire run, not each case. A budget below the predicted
maximum is allowed and visibly warns that coverage may be incomplete.

Actual live measurements are recorded in the dated validation sections below.
Existing historical `ai-live-evaluation.json` is an earlier experiment, not evidence for this suite.
A green contract run proves checked code contracts, **not model quality**.

## Routine workflow after each change

1. Apply any actual schema migrations. `make backend` already uses Uvicorn reload;
   otherwise restart the backend after Python/model configuration changes. The
   evaluator refuses to label old imported code as a new source version.
2. Open `/admin?section=evals` and choose the test target: all stages, intent,
   retrieval, conversation, grounded RAG, or the full advisor pipeline.
3. Use live + regression for repeatable model experiments. Choose repetitions and
   the explicit call cap (the UI shows the predicted maximum), then use automatic
   compatible baseline or select an existing completed run. The displayed default follows the selected suite (calculated from the current selected scope); a user-edited cap is preserved.
4. Click once to enqueue. Follow progress/cancel if necessary. There is no paid work
   on page load. Expand a case to see its exact input, expected output, frozen DB
   reference, criterion descriptions and actual output.
5. Read the large **quality /100** card, acceptance gate, coverage, per-stage scores
   and comparison. Negative latency delta means faster. An incomplete run has no
   final quality score. If no compatible v3 baseline exists, the first full run is
   the baseline; repeat the same target/profile after the next approach change.

The current primary number uses `task-family-exact-v3`:

```text
case_success = 1 only if all criteria pass in every repetition
family_score = successful_cases / selected_cases within a task/family
stage_score = mean(family_score across that stage's selected families)
quality_score = 100 * mean(stage_score across selected stages)
```

Release gate requires complete coverage, zero target errors, zero critical failures,
primary score>=90 and every selected family>=90. Exact fractions are used before
presentation rounding. A high score is not a pass if one request raises an error.
Repeated paraphrases do not give one family more weight. A subset is scoped to its
selection and cannot mark the entire current version tested. Old v2 records retain
their original task-only scores/policy and are not compared as v3 baselines.

All current rubrics are deterministic because this application's outputs are structured
fields, IDs and whitelisted source claims. Adding an LLM judge for these facts would
add cost and uncertainty without establishing truth. A future free-form helpfulness
judge needs its own versioned rubric, distinct budget and human calibration; it is
not implemented or silently substituted for these checks. Subjective purchase/fit
relevance remains explicitly unjudged.

DB-dependent gold is resolved in `oracles.freeze` when an experiment is created,
before candidate execution, and stored in each case's `reference`. SQL gold is an
independent complete set of eligible IDs/counts; empty/nonempty expectations are
computed from that same frozen population, not a guessed inventory requirement.
Grounding gold freezes current typed facts, units, allowed wording and every requested
fact/unknown limitation. The generator must cover all requested facts. Conversation
cases specify every turn, rather than checking only the final state. Pipeline cases
freeze expected conditions/counts first; permitted answer facts for returned IDs
are constructed before generation and stored with the trial. Their rank relevance
is limited to SQL eligibility, extraction/preferences and evidence checks, not
human semantic relevance labels.

The central grader rejects missing, extra and non-Boolean criterion results; a target
cannot pass by returning only one true assertion. Grader/instrumentation failures
make coverage incomplete instead of falsely grading the model as wrong. A forged `validated` response flag
cannot pass the pipeline's independent claim/unit/identity/coverage checks. Source
or corpus drift before/during a run invalidates its completed-quality claim.

## Historical v5.1 dataset card (preserved)

`backend/app/content/evals/shoe-v5.json` contains 160 authored examples. Earlier
files and historical run snapshots are retained; old scores are not reinterpreted. Labels are
synthetic or reproductions of audit failures, with `needs_human_review` on every
case. They are not sampled production traffic, expert adjudications or a measure
of real-world shopping satisfaction. No visitor conversations or identifiers
were copied into this dataset.

| Target | Cases | What the oracle checks |
| --- | ---: | --- |
| Intent extraction | 51 | Exact hard/soft fields, unsupported needs, generation identity |
| Intent evidence guard | 20 | Reject invented/conflicting numeric/brand conditions |
| Intent merging | 12 | Preserve prior constraints; explicit replacements/removals |
| References | 13 | Current/previous result ordinals, names, ambiguity |
| Follow-up route | 11 | Question/comparison/refinement and conserved constraints |
| Grounding guard | 9 | Forged/missing IDs, units/values, omitted mandatory claims |
| Grounded generation / production RAG | 12 | 8 isolated model-generation cases and 4 real deterministic answer/comparison paths |
| Retrieval | 16 | Independent SQL eligibility, identity recall/rank and no empty false pass |
| Multi-turn graph | 6 | Actual graph transitions, soft refinements, explicit conflicts |
| Fault isolation | 6 | Provider/context failure, empty results, stale snapshot, hostile text |
| Complete advisor pipeline | 4 | Fresh extraction → SQL/vector retrieval → independently checked grounded response |

The 136 regression, 19 holdout and 5 development cases are separated by semantic
family. Paraphrases of the same family cannot appear in different splits; schema
validation enforces this. Smoke is an explicitly marked subset, not a new split.
Contract mode selects 76 regression cases; live mode selects the remaining 84
model/embedding cases across all splits (up to 91 calls for one full pass).
Embedding-only targets consume local models, not Metis calls.

Examples cover Persian/Arabic/Latin digits, kg/g and cm/mm, inclusive/exclusive
and inverse bounds, real zero values, negation, unspecified/unknown values,
Persian and English names, exact generations, size as an unverified purchase
requirement, contradictory requirements, prompt injection, no eligible products,
partial results and model unavailability. E.g. `conversation_soft` must preserve
Nike and weight below 250 g after “فوم نرم تری داشته باشه”. Reference cases require
the actual first and third product IDs, not the model's inferred selection.

Each case records stable ID, family, split, task, tags, critical/quality severity,
input, explicit expected outcome, review status and a declared call bound. Every case also has a typed task-specific expected
output and a versioned rubric listing every criterion with its expected Boolean
result and description. Unknown expected fields, missing rubric criteria and
unspecified conversation-turn outputs are rejected by schema validation. Dynamic
catalog facts are read independently from normalized measurement rows; saved
recommendation snapshot claims are not promoted to current catalog truth.

## Graders, metrics and release interpretation

- Intent: exact field match, source validation, and field-level TP/FP/FN,
  precision/recall/F1. Micro-F1 aggregates labeled fields only. An empty correct
  intent has no invented perfect field score when the denominator is zero.
- Retrieval: SQL conditions are checked against an independent reference population,
  including expected result count. Identity targets report recall@9 and MRR@9.
  These measure finding a named item, not human judgments of relevance or fit.
  Embedding cases skip explicitly if required E5 vectors/assets are unavailable;
  a lexical fallback is not silently credited as an embedding pass.
- Grounding: the independent grader checks response type, product IDs, typed values,
  units, allowed factual wording/follow-ups, mandatory evidence, uniqueness and recommendation
  order. `True` is not accepted as the numeric value 1. No model grades itself.
  Public response text/cards/referenced IDs must also agree with those claims.
  Numeric gold completeness is independently checked against SQL before generation;
  a production context that omits a requested measurement cannot silently redefine gold.
  The 8 live grounding cases deliberately test the generator component, including
  answer/compare formats. Production numeric answers/comparisons bypass generation;
  the 4 free production-path cases exercise that actual behavior separately.
- Conversation: the actual graph executes each scripted message and is checked
  after every turn. Historical result IDs are distinct from current result IDs.
- Faults: deliberate provider and context failures must preserve valid cards and
  expose the safe fallback. Context-local provider guards avoid global mocks that
  could affect other users or conceal unexpected live calls.

A case passes only if **all** its repetitions pass. Errors count as failures;
skipped/missing trials reduce coverage and never count as passes. The initial
engineering gate requires full coverage, a task-balanced score of at least 90/100 and **zero
critical failures**. Any observed critical failure rejects the run even if other
cases could not execute. Interrupted/cancelled/budget-limited or drifting-source
runs cannot establish a complete quality claim. These thresholds need human
calibration; they are not an industry certification or automatic deployment gate.

The panel shows overall coverage, critical IDs, per-case checks/actual outputs,
per-task/tag slices, field F1, identity retrieval metrics, p50/p95 case latency,
provider calls and reported token usage. Target p50/p95 and grading time are
reported separately from total harness time; API quota waits are excluded from
target timing. Local encoders/query caches are process-local, possibly warm. This
is an observed latency comparison, not a controlled cold-cache performance benchmark. Missing usage is marked unknown; money
is not fabricated from unavailable provider pricing. Repetitions measure
observed stability; all-pass is deliberately conservative.

Wilson intervals assume independent observations. This small curated dataset has
related cases and is not a random sample of traffic; its interval does not establish
population accuracy. Paired improvements/regressions are observations on these same
cases, not a claim of statistical significance. A smoke pass is not a full-suite pass.

## Reproducibility and comparisons

Each persisted run freezes its selected inputs and oracles plus SHA-256 fingerprints
of the dataset, evaluator implementation, backend source, dependency locks/installed
library versions and prompt/schema sources. Git HEAD and dirty state are supplementary:
uncommitted code changes are still detected. The configured model identifier and
generation options are recorded; a provider alias is not proof of immutable weights.

The corpus fingerprint includes canonical product document hashes, all stored
CLIP/E5 vector values/model keys/content hashes, observed image SHA/URL versions
and the allowed brand vocabulary. It does not fetch images or re-embed the catalog.
An unobserved remote image change is outside that fingerprint's guarantee.
Source/corpus changes during a run make it incomplete. The worker rejects running
changed files through an old imported process: restart the backend after edits.

Automatic baseline selection finds the latest earlier completed compatible run
(up to the last 100 completed runs); the operator can select an older run from the
paginated history. Compatibility requires identical mode, dataset/evaluator/corpus,
repetition count, score policy and frozen selected cases/oracles (including resolved references), with full coverage and neither
gate marked incomplete. Code/model/prompt changes are allowed: they are the treatment
being compared. Different catalog revisions need a fresh baseline. Comparison returns
changed/improved/regressed case IDs, quality-score delta, baseline/current scores,
target and harness latency deltas, call-count and token deltas. Explicit incompatible
baselines are rejected before any model invocation; automatic selection ignores them.

## Human calibration workflow

Each case output has a separate review form (verdict and 1–5 scores). Review records
belong to the admin reviewer; they do not silently overwrite expected labels or the
automatic gate. The UI does not publish reviewer/visitor identities.

Use the following anchors, check the stored inputs and underlying sources, and
have two domain reviewers independently review a representative selection of hard,
ambiguous and negative examples before adjudicating disagreements:

| Axis | 1 | 3 | 5 |
| --- | --- | --- | --- |
| Relevance | Violates the need or exact identity | Partly aligned; material preferences missing | Satisfies known hard needs and ranks meaningful options |
| Faithfulness | Invented or contradictory claim | Mostly sourced but incomplete/unclear | Every material claim supported; unknowns explicitly preserved |
| Helpfulness | Unusable or misleading | Usable with avoidable confusion | Clear actionable Persian answer with appropriate limitations |

Any invented inventory/price/measurement or wrong generation should be rejected
regardless of an average score. Add adjudicated real failure families to regression;
create new family-separated holdout examples not used for prompt tuning. The present
holdout is public to repository collaborators, so it is not a secret unbiased test.
Version dataset changes and retain prior run snapshots. Do not relabel a failing
case merely to make the current model green. Human review coverage remains zero
until actual reviewers do this work; UI test reviews are synthetic and isolated.

## Execution, persistence and safety

Migration `009_evaluation_experiments.py` adds runs, per-case/trial results and
separate reviewer records. It does not alter catalog data or embedding dimensions.
Runs/results stay in PostgreSQL across restarts. There is a unique partial index
allowing at most one queued/running experiment globally. The admin GET history is
paginated; active-run detection is global, independent of the displayed page.

HTTP handlers only enqueue and commit. The async application worker claims one run
in a short transaction and evaluates off the event loop. Results/usage/progress are
committed separately. A 180-second lease with owner nonce prevents stale workers
publishing a new owner's result. Expired/abandoned work becomes interrupted and is
**not retried automatically**, avoiding duplicate charges after a crash. Cancellation
stops subsequent calls; an in-flight request can finish and remains counted.
Provider admissions are bounded before SDK invocation, no automatic provider retries.
The worker reads its minute quota and waits before starting a case if its declared
maximum would exceed the remaining capacity. Waiting polls cancellation and is
recorded separately from target time; daily/global quota exhaustion stays incomplete.
Live runs also use evaluation-specific limits (30/minute, 200/day defaults), shared
application capacity and the global daily cap. This is a call cap, not a currency cap.

All evaluation endpoints require the existing admin session; POSTs require CSRF.
Raw responses to synthetic cases are bounded before storage; provider exception
contents, keys, private env files and actual visitor prompts are not stored in the
eval dataset/report. The console and stored error reasons use error classes/codes.

`EVALUATION_WORKER_ENABLED=true` and `EVALUATION_AUTO_CONTRACT=true` enable a free
regression experiment once per new backend code/dataset at startup. They never
start live Metis calls. An existing attempt for that source prevents a restart loop
from silently repeating failures; retry through the panel after investigation.
Workers are disabled in test clients; test DB schemas isolate run/review fixtures.

Operator/CI full free check, from repository root with the existing environment:

```sh
PYTHONPATH=backend .venv/bin/python -m app.evaluations --profile all --output .local/evals/contract-all.json
```

`make eval-offline-all` uses this scope; `make eval-offline` runs regression only.
The CLI deliberately exposes no live switch. It persists results and exits nonzero
when the gate does not pass. It recovers expired leases as interrupted before
creating its own free run; it never resumes old paid work and refuses active queues.
CI migrates a private fixture DB, imports the four public test products, runs all
free cases and uploads a report artifact. CI fixture corpus hashes differ from the
full local catalog; do not compare them as if they were the same retrieval corpus.
Workflow configuration is not proof of a successful remote CI execution.

Current result-integrity checks also reject duplicate/out-of-range trial identities,
unknown selected IDs, missing/non-boolean rubric checks and pass/check contradictions.
Corrupt results have no final quality score. Current version metadata is generated
from runtime selection; latest actual local results and remaining live/human gates
are in [December17 verification](verification-2026-12-17.md).

## Implementation map and verification

- `evaluations/{schema,contracts,dataset,oracles,grading,targets,runner}.py`: typed cases/provenance,
  independent grading, actual production targets, bounded persisted execution.
- `models/evaluations.py`, `repositories/evaluations.py`, `services/evaluations.py`:
  schema, short persistence operations, creation/detail/comparison/reviews.
- `api/evaluations.py`, `main.py`: authenticated HTTP and worker lifecycle.
- `services/ai_runtime.py`: context-local budget/observation guards and separate eval quota.
- `frontend/src/components/admin/`, `lib/evaluations.ts`, `pages/Admin.tsx`: RTL panel.
- `backend/tests/test_evaluations.py`: meta-evaluation, limits, auth/CSRF,
  grading faults, no-network guarantees, runtime drift and lease/crash checks.
- `frontend/e2e/evaluations.spec.ts`: synthetic browser API fixtures; verifies panel
  behavior/budgets/reviews/cancel and responsive width, not model performance.

The initial November29 delivery passed72 free contracts; that is historical
implementation evidence. Use [the latest dated verification](verification-2026-12-17.md)
for executed results and [eval-current.md](eval-current.md) for current definitions.
Free contracts do not establish actual-model quality, independent human relevance,
provider availability, production load or public deployment readiness.

Design follows task-specific checks, representative edge/adversarial examples,
component-level evaluation, frozen datasets and human calibration described in
[OpenAI evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
and [LangSmith evaluation concepts](https://docs.langchain.com/langsmith/evaluation-concepts).
The exact thresholds, cases and safety policies here are RAD engineering decisions.

## v3 validation changes

Real v2 holdout failures drove three regressions: high shock absorption is supported
qualitative cushioning; forefoot height in mm is not drop; numeric field F1 must
agree with exact match on 250 vs250.0. The consumed three cases were moved to
regression before six new synthetic family cases were added to holdout. Original
experiments/labels are retained; no claim of a private human-adjudicated test set.
Optional derived comparison facts are no longer required for a plain measurement
question. Every requested measurement/unknown and mandatory limitation still is.

For focused debugging, authenticated run creation accepts `case_ids` constrained
to the selected mode/target/profile; an empty, duplicate or unknown list is rejected.
A focused retest is not an official full-suite comparison or a full-suite pass.

Run provenance freezes a public Metis pricing snapshot. Cached input and cache-write
token counts are used when available. Unknown cached counts are estimated at normal
input rates, with assumptions exposed. No explicit cache creation is requested.
Missing token usage yields unknown monetary amount (known subtotal separate).
The estimate is in the provider tariff currency, not a confirmed wallet debit or
invented toman conversion. Public tariff source: [Metis pricing metadata](https://api.metisai.ir/api/v1/meta/providers/pricing),
linked by the [official pricing page](https://docs.metisai.ir/pricing/).
Validation results and independent limitations will be recorded in the task report.

## Final measured validation on 2026-11-29

[Machine-readable results](evaluation-validation-2026-11-29.json) distinguish the
84-case v3 run (76 pass, score92.63, gatefail) from the focused v4 retest (8/8 pass,
score100). The latter is not a full v4 result or an official paired whole-suite
comparison: references/graders were corrected between experiments. Original runs
remain unchanged in the admin history, and focused runs are labeled explicitly.

Additional fixes discovered by that real run: English inverse weight bounds and
negative drop signs; explicit gym-category recovery; deterministic pure brand
removal; no invented weight attribute for unspecified comparisons. The two flexible
gym cases now declare two exact legitimate preference variants (flexibility high,
with or without redundant usage gym). Alternatives cannot drop required preferences
or accept arbitrary extra criteria. Generic reference cases request no attribute
when the user specified none; pending topics and explicit attributes remain enforced.
The consumed negative-drop family moved to regression.

The two live experiments consumed97/100 authorized calls,332974 input and15878
output tokens,265.029s summed worker wall time. Public-tariff estimate including
reported cache use: USD0.0215636465; unknown usage0. This is not a wallet debit.
The removal-only retest used zero model calls. No paid retries were automatic.
All current judges remain deterministic; human label calibration and subjective
semantic relevance/fit assessment have not been claimed completed.

## Judge audit and measured validation on 2026-11-30

[Dated machine-readable report](evaluation-validation-2026-11-30.json) separates
fresh inference, focused repetitions, and offline regrading. Four initial failing
tests reproduced Boolean/numeric equality, unsupported follow-ups, missing SQL gold
facts and truncated deterministic answers. The judge matrix also corrupts values,
types, units, evidence IDs, product identities, wording, public text/cards/references,
duplicates, empty output and response type, with valid positive controls.

The free production RAG cases now exercise actual numeric answer/comparison paths,
not merely isolated generation. Deterministic answers preserve all requested facts;
neither the old eight-claim truncation nor the large-context twelve-fact truncation
may hide later products. Recommendation generation retains its existing prompt cap.
The large deterministic context stays bounded by nine products and six attributes;
the model draft's twenty-claim limit does not truncate these local responses.

Fresh full live run `8ffd9a2a-a812-4853-8960-ea7241adc067` had81/84 passing cases,
quality95.18/gatefail: two false-negative references and one actual provider
ReadTimeout. The references rejected a legitimate redundant `usage=walking` and
the standard distance abbreviation `km`. v5.1 explicitly permits both exact walking
variants, still rejects unrelated preferences, and recognizes distance units. The
consumed distance family moved from holdout to regression; no unseen holdout claim
is made for it. Original stored records remain unchanged.

The explicit focused retest `5d8886d0-fd56-4904-abf6-aeb0989d675b` ran those three
cases three times:9/9 trials passed, score100, including all three empty-pipeline
trials. There was no automatic paid retry. Regrading the saved full-run outputs
against corrected references gives83/84 and95.83/gatefail because the original
timeout remains a failure. This is an offline diagnostic, not new model behavior,
a replacement historical score, or a formal baseline comparison.

Together the paid runs used98/100 budgeted admissions,376.872s worker wall time,
328800 known input and16486 known output tokens. One timed-out call reported no
usage, so total tokens/cost are unknown. The known public-tariff estimate subtotal
is USD0.021717663; the focused run alone is USD0.001078363. Rates were rechecked
against the public Metis metadata on2026-11-30 and matched the frozen snapshot.

The later large-context boundary correction was validated with free checks, not
another paid whole-suite run. The report preserves that source distinction. Final
free contract76/76 passes; backend318 tests pass, Ruff and mypy92 modules pass.
Frontend code was unchanged and its tests were not rerun in this task. No full
paid v5.1 result or population-level accuracy claim is inferred from these results.


## Authorized publication validation — 2026-12-01

The complete live v5.1 suite ran on clean commit419e21d / application hash
`52f7b2d3a4adab3d4c41ddc3506205e13dd9801ffae6b52c1903763e8deb3ac9`.
Run `115ff3ed-fc44-42a0-a77f-8a868548a729`:83/84 cases pass,1 target validation error,
macro exact-case score99.67, full coverage, no critical failures, gate pass. It uses
real `gpt-6-luna` inference and deterministic graders; it is not population accuracy.
There was no compatible final-protocol live baseline, so no formal improvement is
claimed. This establishes a full-suite baseline for compatible future experiments.

The failing synthetic query was `برای کوه سایز ۴۲ میخوام` (`intent_hiking_size`).
The provider returned successfully; domain validation raised `ValueError`, wrapped
as `IntentUnavailable`. Original rejected payload/specific rule is not in the bounded
receipt, so root cause is not asserted. Focused run `b4dc63d8-f679-439f-bc4d-9b3763c9ba47`
repeated that case3 times:2 passes,1 identical error. Because all repetitions must
pass, that subset's exact-case score is0 and gate fail. This does not replace the
full-suite83/84 result, and the defect remains open; no guard or gold was weakened.

Total87 admissions within task cap100,289931 input tokens,13872 output tokens,
no unknown usage, estimatedUSD0.020343037. Actual wallet debit is unverified. A fresh
public tariff check matched the frozen Nov29 tariff. Full-run wall361.93s, target
p50/p953.69/9.49s; focused-run wall17.77s. No automatic paid retries, code/prompt/
corpus/re-embedding changes or hidden model-judge charges occurred in this validation.
See [sanitized measured report](publication-validation-2026-12-01.json); detailed
receipts remain ignored locally and are visible through authenticated admin run detail.


A later remote load test exposed a real HTTP/session finalization race. A controlled
lock-holder reproduced409 instead of200 before the fix. Only finalization now waits
with transaction-local PostgreSQL lock_timeout=2s; admission stays NOWAIT. The complete
local suite339 passed, then both final short-lock and timeout parameter cases passed.
Free contract run `b7348953-f9d5-47a8-a148-52e988da9ab9` on new application hash
`19c2810121316aa3cbfd15b77f7d66eda35f3217f5033595d5e4c3ff3b0080dd`
passed76/76,100,0 calls. Prompt/evaluator/retrieval/model options did not change.
The paid84-case result above belongs to the pre-lock-fix hash; it is not a new full
paid evaluation of the repaired hash. Total paid admissions remain87, with no paid
retries for the transport-only change. The independent hiking/size defect remains.
