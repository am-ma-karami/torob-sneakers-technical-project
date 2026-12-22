# RAD documentation map

Start with repository `MEMORY.md` for the current checkpoint, then read only the
relevant row. Source, migrations and fresh checks override historical reports.

## Current operating guides

Start with [architecture](architecture.md), [agentic engineering and development
process](agentic-engineering.md), [development harness](development-harness.md),
[generated eval metadata](eval-current.md) and [latest model/chat verification](verification-2026-12-20.md).
The dated rows below are delivery snapshots: their then-current counts, publication
status and model results must not be presented as the current state.

| Task | Read | Code map |
| --- | --- | --- |
| Current architecture / agentic development | [architecture.md](architecture.md), [agentic-engineering.md](agentic-engineering.md) | Source-mapped boundaries, context/memory/tool roles, eval integrity, tradeoffs and open gates |
| Business pilot / seller feeds / product outcomes | [business-pilot.md](business-pilot.md) | 30-model hypothesis, comparable offers, private funnel and feedback, prospect package; no signed partners/revenue claims |
| December17 prioritized product improvements | [implementation and checks](improvements-2026-12-17.md), [buyer review protocol](buyer-review-protocol.md) | buying freshness, human output review, uncertainty, scheduled local maintenance and generated eval metadata |
| Reviewed replica claims / price hypotheses | [replica-evidence-2026-12-12.md](replica-evidence-2026-12-12.md) | four master listings + one high-copy claim; scoped description/attribute extraction and separate uncalibrated price hypothesis; local commit only |
| Card click area / foreign-source quality | [card-navigation-quality-2026-12-12.md](card-navigation-quality-2026-12-12.md) | one product link above divider; separate qualified source estimates and source evidence; local commit only |
| December8 audit remediation / verified local release | [release-fixes-2026-12-08.md](release-fixes-2026-12-08.md), [receipt](release-fixes-2026-12-08.json) | model serving/preflight, real HTML status/SEO, CLS/CI/security patch,65 fresh IR-buying models;776 backend/174 browser; final live112/112 PASS,258/265 calls; local-only/no publication |
| Final audit before release, audit-only | [final-system-audit.md](final-system-audit.md), [receipt](final-system-audit-2026-12-08.json) | source c334376;753 backend/51 frontend/159 browser/162 free contracts;3501 vectors verified; default Docker encoders, stale buying coverage, CLS and release gates documented; no fixes/publication |
| Shoe photo facing / reviewed sources | [image-orientation-2026-12-08.md](image-orientation-2026-12-08.md) | imageOrientation.json/ts, ProductImage, FeaturedShowcase/OrbitStage; left-facing presentation, exact-source exceptions and preserved originals; explicit publication authorized |
| December8 UI polish / exact checkpoint | [ui-polish-2026-12-08.md](ui-polish-2026-12-08.md) | local design branch; mobile colors/detail, sticky RTL comparison, shared cutouts/typography, compact advisor entry and distinct hero controls; backup58376af, no push |
| Accepted homepage / exact rollback | [home-studio-refresh-2026-12-07.md](home-studio-refresh-2026-12-07.md) | charcoal/mint home;3 selected GLBs with native scroll/drag, Pegasus omitted; real quick links and comparison; canonical default includes0659be1; design and backup92b1e6a published; exact recovery documented |
| December7 buying-data refresh / observed price comparison | [commerce-data-2026-12-07.md](commerce-data-2026-12-07.md), [receipt](commerce-data-2026-12-07.json) | bounded refresh_stores/snapshot_parser;45 domestic refreshes/21 eligible models;3 new foreign offers;3-domain median evidence; local6h workers |
| December5 guided shopping / price / eval delivery | [shopping-readiness-2026-12-05.md](shopping-readiness-2026-12-05.md), [machine receipt](shopping-readiness-2026-12-05.json) | guided native tool planning;274 cases;162 free pass; latest full live111/112 FAIL before final focused12/12;12 offer refreshes/13 seller claims |
| Earlier real-vector / RAG / API / browser verification | [system-verification-2026-12-05.md](system-verification-2026-12-05.md), [machine evidence](system-verification-2026-12-05.json) | make verify-retrieval; full live109/111 before final two repairs, focused6/6 afterward; whole-suite final live gate remains unverified |
| Exact 45-item screenshot checklist | [harness-checklist.md](harness-checklist.md) | 35 verified within tested scope,9 partial,1 unverified; per-item evidence |
| Push / CI / actual-model validation | [publication-validation-2026-12-01.json](publication-validation-2026-12-01.json) | CI pass after browser-path fix; live83/84, focused2/3; remaining defect explicit |
| Harness audit / current gaps | [harness-engineering.md](harness-engineering.md) | core/observability, services/llm, tests/test_harness |
| Safe development / Definition of Done | [development-harness.md](development-harness.md), root AGENTS.md | Makefile, scripts/doctor, check_architecture, check_staged_secrets |
| Scheduled source refresh / market freshness | [source-maintenance.md](source-maintenance.md) | Hourly calendar job, catch-up, single-run lock,80 Iranian then20 foreign reviewed listings, truthful per-market status |
| Database persistence / transfer / backups | [database-operations.md](database-operations.md) | scripts/database.py, compose.database.yaml; full snapshot, empty-target recovery, private artifacts |
| Public lightweight demo | [clone-to-run README](../README.md), [demo verification](public-demo.md) | One shared sample photo, public-only gzip, isolated first-run seed; optional own AI key/weights |
| Fresh checkout / database | [setup.md](setup.md), [embeddings.md](embeddings.md) | config.py, db/session.py, alembic/versions |
| Search / SQL / ranking | [hybrid-search.md](hybrid-search.md), [finder-experience.md](finder-experience.md) | services/recommendations, recommendation_scoring, search_intent |
| Advisor / graph / state | [agentic-engineering.md](agentic-engineering.md), [initial delivery](conversational-advisor.md) | services/advisor_graph, advisor_followup, requirement_changes, schemas/advisor_state |
| RAG / evidence / historical answers | [agentic-engineering.md](agentic-engineering.md), [initial delivery](agentic-rag.md) | services/rag_context, rag_generation, core/ai_errors |
| Persian understanding coverage / historical releases | [eval-language-coverage.md](eval-language-coverage.md), [system verification](system-verification-2026-12-05.md) | v6.6:274 cases; previous versions preserved;162 free/112 live; full and focused results remain separate |
| Current model/chat verification | [verification-2026-12-20.md](verification-2026-12-20.md), [broader local audit](verification-2026-12-17.md) | Monetary-limit preservation; full pre-fix live fail versus focused corrected pass, free contracts, real HTTP chat and pending final full run |
| Current eval version / exact counts | [eval-current.md](eval-current.md) | generated from runtime selector; CI drift check |
| Eval workflow / gold / metrics | [llmops-evaluations.md](llmops-evaluations.md) | app/evaluations, api/evaluations, components/admin |
| Agent observability / manually authored metric gold | [agent-observability.md](agent-observability.md) | protected trace waterfall, version-isolated KPI populations,67 manual contracts, in-panel assessments, model-eval links |
| Staged observability delivery | [observability-roadmap.md](observability-roadmap.md), [measured evidence](observability-validation-2026-12-04.json) | explicit goals, reproductions, acceptance gates and measured follow-up results |
| AI operation controls | [ai-reliability.md](ai-reliability.md), current harness report | ai_runtime, ai_jobs, ai_maintenance |
| Agentic security / abuse regressions | [agentic-security.md](agentic-security.md) | core/ai_security, services/ai_jobs, llm, rag_context, tests/test_agent_security |
| Backend/browser security and production permissions | [backend-security-2026-12-08.md](backend-security-2026-12-08.md), [http-security.md](http-security.md) | strict config/replication/HTTP guards, bounded source decoding, admin retention, patched Pillow/Transformers, real-vector compatibility and remaining deployment checks |
| Commerce / sources | [data-contract.md](data-contract.md), [store-links.md](store-links.md), [domestic-crawls.md](domestic-crawls.md) | importers, repositories/offers |
| Compact store rows and separate evidence page | [compact-evidence-2026-12-12.md](compact-evidence-2026-12-12.md) | Photo/specification flow, seller-first short labels, price-signal fallback and mobile compare color control |
| Listing evidence on cards and product headings | [quality-evidence-2026-12-12.md](quality-evidence-2026-12-12.md) | Seller claims / statistical price / AI separated; unknown authenticity, all-model source audit and v6.7 eval evidence |
| Store quality / domestic coverage | [offer-quality.md](offer-quality.md) | migration011; independently reviewed seller statements, country provenance, optional price hypothesis and private audit queue |
| December5 context/memory/model policy and Iranian data quality | [ai-data-engineering.md](ai-data-engineering.md) | /admin?section=dataset; read-only report, scoped store RAG, legacy-memory safety, per-product E5/CLIP fallback,20 manual golds |
| December5 domestic expansion / foreign fallback | [domestic-expansion-2026-12-05.md](domestic-expansion-2026-12-05.md) | 52 new links/28 models; honest no-domestic card; current authorized eval worker |
| UI / photography / 3D | [design-system.md](design-system.md), 3d-intro/ | frontend/components, styles, shoe-studio |

Dated JSON reports are observations for their recorded source/dataset, not perpetual
accuracy certificates. The source audit is `harness-validation-2026-12-01.json`; the subsequent push, CI and actual-model evidence is `publication-validation-2026-12-01.json`.
Raw inputs, credentials, local caches and detailed private receipts stay outside Git.
