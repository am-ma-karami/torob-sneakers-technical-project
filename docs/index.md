# RAD documentation map

Start with repository `MEMORY.md` for the current checkpoint, then read only the
relevant row. Source, migrations and fresh checks override historical reports.

| Task | Read | Code map |
| --- | --- | --- |
| Exact 45-item screenshot checklist | [harness-checklist.md](harness-checklist.md) | 35 verified within tested scope,9 partial,1 unverified; per-item evidence |
| Push / CI / actual-model validation | [publication-validation-2026-12-01.json](publication-validation-2026-12-01.json) | CI pass after browser-path fix; live83/84, focused2/3; remaining defect explicit |
| Harness audit / current gaps | [harness-engineering.md](harness-engineering.md) | core/observability, services/llm, tests/test_harness |
| Safe development / Definition of Done | [development-harness.md](development-harness.md), root AGENTS.md | Makefile, scripts/doctor, check_architecture, check_staged_secrets |
| Fresh checkout / database | [setup.md](setup.md), [embeddings.md](embeddings.md) | config.py, db/session.py, alembic/versions |
| Search / SQL / ranking | [hybrid-search.md](hybrid-search.md), [finder-experience.md](finder-experience.md) | services/recommendations, recommendation_scoring, search_intent |
| Advisor / graph / state | [conversational-advisor.md](conversational-advisor.md) | services/advisor_graph, advisor_followup, requirement_changes, schemas/advisor_state |
| RAG / evidence / historical answers | [agentic-rag.md](agentic-rag.md) | services/rag_context, rag_generation, core/ai_errors |
| Persian understanding coverage / current release policy | [eval-language-coverage.md](eval-language-coverage.md) | v6.1:227 cases; [measured language validation](eval-language-validation-2026-12-02.json), [daily-use repair evidence](advisor-daily-validation-2026-12-02.json), family-balanced score, zero target-error gate |
| Eval workflow / gold / metrics | [llmops-evaluations.md](llmops-evaluations.md) | app/evaluations, api/evaluations, components/admin |
| Agent observability / manually authored metric gold | [agent-observability.md](agent-observability.md) | protected trace waterfall, version-isolated KPI populations,67 manual contracts, in-panel assessments, model-eval links |
| Staged observability delivery | [observability-roadmap.md](observability-roadmap.md), [measured evidence](observability-validation-2026-12-04.json) | explicit goals, reproductions, acceptance gates and measured follow-up results |
| AI operation controls | [ai-reliability.md](ai-reliability.md), current harness report | ai_runtime, ai_jobs, ai_maintenance |
| Agentic security / abuse regressions | [agentic-security.md](agentic-security.md) | core/ai_security, services/ai_jobs, llm, rag_context, tests/test_agent_security |
| Commerce / sources | [data-contract.md](data-contract.md), [store-links.md](store-links.md), [domestic-crawls.md](domestic-crawls.md) | importers, repositories/offers |
| UI / photography / 3D | [design-system.md](design-system.md), 3d-intro/ | frontend/components, styles, shoe-studio |

Dated JSON reports are observations for their recorded source/dataset, not perpetual
accuracy certificates. The source audit is `harness-validation-2026-12-01.json`; the subsequent push, CI and actual-model evidence is `publication-validation-2026-12-01.json`.
Raw inputs, credentials, local caches and detailed private receipts stay outside Git.
