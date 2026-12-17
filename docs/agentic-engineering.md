# Agentic engineering: current system and development process

Reviewed against source on 2026-12-17. Read this with [architecture](architecture.md),
[development harness](development-harness.md), [generated eval reference](eval-current.md)
and the [dated verification receipt](verification-2026-12-17.md). Dated delivery
reports preserve earlier behavior/results; they are not current operating contracts.

## Two different agent workflows

1. **Development with a coding agent:** repository instructions, focused context,
   reproductions, bounded changes, verification and human-authorized publication.
2. **The product's advisor:** an application-owned bounded LangGraph using typed
   proposals, read-only search, source-grounded answers and persisted conversation
   state. It is not the coding agent and has no development/admin privileges.

`AGENTS.md` governs repository work; `MEMORY.md` supplies the current checkpoint;
`docs/index.md` selects focused context. They are repository-local, not global model
memory. Human user authorization governs scope, live-call budgets and publication.

## Development feedback loop

| Step | Executed contract / evidence |
| --- | --- |
| Establish context | Read memory/instructions, Git branch/index/diff/recent commits; fresh fetch when available; preserve other contributors' work |
| Locate the responsibility | HTTP in api, logic in services, SQL in repositories, data admission in importers; no new provider clients outside llm.py |
| Reproduce | A failing isolated test or captured result precedes a defect fix; use exact generation, unit and time semantics |
| Specify expected behavior | Author expected input/output/limitations independently; freeze DB-derived facts before the candidate runs |
| Implement narrowly | Preserve unrelated constraints, typed ownership/version/idempotency and existing vectors; migrations are explicit and forward-only |
| Verify by risk | Scoped tests first; unit/service, frontend/browser, free contracts, source fidelity and actual retrieval as relevant |
| Verify the verifier | Corrupt outputs, missing checks, invalid trial IDs and source drift must fail; no gold weakening to obtain green results |
| Check delivery | Architecture/secrets/whitespace, docs and memory; commit/push/deploy only with explicit authorization |

These are supported by executable checks, not just prompt instructions.
`.github/workflows/ci.yml` runs boundaries, eval-reference drift, lint/types, isolated
tests, a fixture-corpus full free eval, build and selected browser journeys. Ordinary
CI has no provider key/live inference. CI fixture results and the full local corpus
are different populations. A configured workflow does not prove a remote run passed.

## AI engineering responsibilities

| Topic | Implementation and tradeoff | Source |
| --- | --- | --- |
| Structured interpretation | LangChain + Pydantic; source quotes, ontology, units and intent guards; model output is a proposal | services/llm.py, advisor_intent.py, search_intent.py |
| Tool calling | One native read-only CatalogSearchTool proposal in guided interpretation; host validates and executes; no arbitrary tool loop | schemas/search.py, services/advisor_tools.py, advisor_graph.py |
| Orchestration | Explicit graph branches, recursion limit8, three-clarification cap; direct guided search and retained legacy confirmation | services/advisor_graph.py, advisor_guidance.py |
| Context engineering | Only relevant typed facts/selected IDs/units/source hashes/limitations; nine products, six attributes; full prompt bounded before provider admission | services/rag_context.py, llm.py |
| Memory engineering | Typed schema3, active soft brand/budget/appearance slots, explicit clearing/refinement, current/previous result scopes; bounded history | schemas/advisor_state.py, services/semantic_preferences.py, advisor_memory.py, advisor_references.py |
| Retrieval | SQL hard eligibility, separate E5 text and CLIP image/text-fallback channels, gated lexical identity matching; pinned local encoders | services/recommendations.py, recommendation_scoring.py, model_policy.py; embeddings/ |
| Ranking | Deterministic heuristic, observed Match Score distinct from coverage and retrieval similarity; conservative missing-data ranking | services/recommendation_scoring.py |
| Shopping | Fresh reviewed domestic price evidence; optional within-result price/match Pareto ordering, not a market-wide cheapest claim | services/advisor_shopping.py, dataset_quality.py |
| Grounding | Independent ID/value/unit/wording/order/limitation validation and source re-read; deterministic fact answers/fallback | services/rag_context.py, rag_generation.py |
| Reliability | Short transactions, operation admissions, owner/revision/request IDs and deferred-job leases; no automatic paid retry after uncertain work | services/advisor.py, ai_runtime.py, ai_jobs.py |
| Security | Least-authority tools, strict schemas/SQL and owner checks, safe bounded context/source fetching; injection filtering is defense in depth | core/ai_security.py; services/llm.py; docs/agentic-security.md |
| Observability | Internal request/stage traces, timings, errors, fallback, admissions, actual reported token usage; separate eval/synthetic/public populations | core/observability.py; docs/agent-observability.md |
| Evaluation | Versioned cases, frozen independent references, exact per-family/stage grading, compatibility hashes, incomplete/invalid-result gates | evaluations/; docs/llmops-evaluations.md |

Source paths in the table are relative to `backend/app` unless marked as docs.
LangChain is the provider/structured-output adapter; LangGraph is orchestration.
Neither replaces retrieval, ranking, authorization or evidence validation.
LangSmith/Langfuse are not deployed observability services here; LangSmith tracing
is explicitly disabled around graph/provider calls. E5/CLIP constitute multiple
model roles and text/image retrieval, not a trained counterfeit detector or an
image-upload assistant. No fine-tuning, multi-agent team or learning-to-rank is claimed.

## Example: preferences, refinement and evidence

For «برای پیاده‌روی ترجیحاً نایکی، ارزان و بادوام», separate walking eligibility,
soft Nike preference, affordability and durability evidence. A preference is not
silently promoted to a mandatory brand or invented numeric budget. Durability uses
recorded reference-model wear evidence where present, not a guarantee of lifespan.
Only eligible fresh domestic observations participate in price comparison.
«بودجه مهم نیست» clears the budget dimension while retaining the other known needs;
«اولی» resolves against server-owned result positions, not an arbitrary model ID.
Ambiguity is clarified or exposed with a limitation, never falsely marked satisfied.
This example describes intended checked behavior, not a fresh successful provider
request; current provider connectivity remains a separately open gate.

## What eval establishes

Use [eval-current.md](eval-current.md) for exact live-selected metadata rather than
copying version counts into operating guides. On this review it selects v6.10:
320 cases, 208 free contracts and 112 live-mode cases. Live-mode includes local
embedding targets as well as paid model targets; full declared provider admissions
sum to121. Definitions are not execution results.

Cases cover interpretation, hard constraints/soft preferences, retrieval identities,
multi-turn state/refinement, source/commerce evidence, grounding, pipeline behavior
and failure paths. They are engineering-authored synthetic/reproduced cases whose
gold still needs independent human review. Dynamic SQL/fact references are frozen
from the run's corpus before execution; expected answers are not copied from the
candidate's output. Automated deterministic grading is appropriate for these exact
contracts; it does not supply human judgments of helpfulness or shoe fit.

The gate requires complete coverage, zero target errors/critical failures and exact
score/family thresholds. All criteria in every repetition must pass. Duplicate or
invalid trial identities, missing/non-boolean checks and pass/check contradictions
cannot certify completion. Dataset/evaluator/prompt/model/options/backend/corpus
fingerprints govern reproducibility; focused retests cannot substitute for a full
run. Public/consumed holdout families are not a secret unbiased future test set.

Latest recorded local evidence is 904 backend/tool tests, 74 frontend unit tests,
195 browser cases and 208/208 full free contracts, plus actual stored-vector/encoder
and backup-restore checks. These were executed in the dated audit, not rerun by
this documentation review. Browser model/admin fixtures are mocked where declared.
No current passing full live-model run or independent human buyer outcome exists;
the last recorded Metis connectivity probe timed out. Historical live results retain
their original versions and cannot establish current accuracy.

## Product and operational limits to present honestly

- The December17 snapshot has1167 shoes and3501 vectors. Of1167 models,379 have a
  domestic link and41 have an eligible fresh domestic snapshot at capture time;
  links alone do not establish stock or buyability. Freshness changes over time.
- Seller declarations, statistical price inference and optional model analysis are
  distinct evidence. Price/photo alone cannot establish physical authenticity or
  replica tier/country. Price-quality thresholds are not independently calibrated.
- Product outcomes record observed funnel/helpfulness events; without real labels,
  purchases or revenue evidence, no conversion/PMF/satisfaction claim is justified.
- Custom observability measures technical signals, not semantic truth. It does not
  measure TTFT because model tokens are not streamed. SLO targets are initial policy,
  not certified service guarantees; missing usage/empty populations remain unknown.
- Native local PostgreSQL and restore checks are verified. Public containers/TLS,
  production load, shared hosting and encrypted off-host recovery need real targets.

## Why these tradeoffs fit this stage

A modular monolith and PostgreSQL/pgvector reduce deployment and consistency work
at the present scale; they concentrate scaling/operational responsibility in one
stack. Typed bounded workflows and deterministic grading reduce cost and audit
ambiguity, at the price of constrained language and extra guard/state complexity.
Local embedding models reduce provider dependence for retrieval but need reproducible
weights and memory on each serving host. Progressive visual enhancement helps the
demo but adds asset/bundle cost; photo fallback and reduced motion remain essential.

The next evidence-driven work is restored provider connectivity plus a newly
budgeted full live eval, independent gold/buyer review, deeper exact Iranian offer
coverage and actual staging/off-host recovery validation. More frameworks alone
would not close those gates.
