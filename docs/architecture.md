# Architecture, implemented boundaries and tradeoffs

Current architecture reviewed against source on 2026-12-17. This describes the
implementation, not a production-readiness certificate. See the [verification
receipt](verification-2026-12-17.md) for executed checks and remaining release gates,
and [agentic engineering](agentic-engineering.md) for the development feedback loop.

## Application and data

RAD is a modular monolith: React 19/TypeScript/Vite/TanStack Query in the browser;
FastAPI/Pydantic services and SQLAlchemy repositories over PostgreSQL/pgvector.
HTTP, business services, repositories and importers have separate responsibilities.
`scripts/check_architecture.py` enforces import boundaries, including the sole
provider adapter in `services/llm.py`. Five explicitly named legacy repository-to-
service adapters remain technical debt; this is not perfect architectural isolation.

Alembic contains forward migrations through 013. Canonical models, exact variants,
measurements with units/provenance, dated store observations, conversation state,
jobs, traces and evaluations persist in PostgreSQL. pg_trgm supports lexical search;
pgvector stores separate 512D CLIP and 384D E5 spaces. A separate vector database is
not required for the present catalog. Git transfers code, not the live database.
[Database operations](database-operations.md) provides private snapshot/empty-target
restore tools and persistent-volume configuration; local restore drills are recorded,
while Docker execution and off-host disaster recovery remain unverified.

## Search and bounded advisor

```mermaid
flowchart TD
    UI[React: catalog, compare, advisor] --> API[FastAPI: validation and ownership]
    API --> G[Bounded LangGraph: typed intent and state]
    API --> MANUAL[Manual criteria: no LLM needed]
    G --> SQL[SQL hard-constraint eligibility]
    MANUAL --> SQL
    SQL --> RET[E5 text, CLIP appearance, lexical signals]
    RET --> RANK[Python deterministic ranking]
    RANK --> FACTS[Selected product facts, source hashes and limitations]
    FACTS --> ANSWER[Constrained language or deterministic answer]
    ANSWER --> CHECK[Independent claim and source validation]
    CHECK --> UI
    G -. stage spans .-> OBS[Protected observability and separate evals]
    CHECK -. validation and fallback outcomes .-> OBS
```

The graph has interpret, merge, decide, recommend, route_intent, refine_search and
respond nodes with recursion_limit=8. Guided discovery searches directly when needs
are actionable; legacy confirmation paths remain supported. Clarification is capped
at three questions, not a guarantee of identifying a user's imagined shoe in three
turns. Conflicts/unsupported evidence are not silently satisfied or discarded.

LangChain invokes the configured Metis model through typed structured output.
Guided interpretation uses a single native `CatalogSearchTool` proposal; the server
validates its arguments and executes the read-only search. This is not a free-form
multi-agent executor. The model cannot select arbitrary IDs, generate SQL, change
authorization, mutate data, call arbitrary URLs or own ranking.

SQL enforces hard constraints. Python combines evidence-based preferences and
query-aware retrieval signals. E5/CLIP vectors are not averaged across spaces;
fresh E5 replaces same-product CLIP text while other products retain valid fallback.
Technical requests give image similarity zero weight. Displayed Match Score is an
engineering heuristic over observed criteria; Data Coverage and retrieval similarity
remain distinct. Missing measurements cannot improve the conservative ranking.
For affordability, `advisor_shopping.py` applies a price/match Pareto ordering only
within retrieved cards with eligible observed domestic prices. It does not claim
the cheapest shoe in the market.

RAG passes bounded facts for at most nine selected products and six attributes,
not the raw archive or whole transcript. Numeric comparisons are deterministic;
generated claims must match evidence IDs, identities, units, allowed wordings,
required limitations and recommendation order. Source hashes are checked again.
Fact-only answers avoid a provider call; invalid/failed generation falls back to
current deterministic evidence. This reduces expressive freedom and adds guard
complexity in exchange for traceable claims. It cannot certify seller authenticity.

Conversation schema3 persists typed needs, semantic preference slots and current/
previous result snapshots at completed-turn boundaries. It is application-managed
JSONB memory, not LangGraph per-node checkpoint recovery or learned personal memory.
Ownership, revision, request idempotency and job leases bound concurrent work.

## UI and product

Persian RTL Glass Studio uses responsive catalog/product/compare/chat flows,
local fonts, shared charcoal/mint tokens and progressive disclosure of quality
evidence. Seller declarations, statistical price hypotheses and optional AI analysis
remain separately attributed. An unknown price is not zero; old observations are
not current stock, and reference-model measurements do not certify a replica.

URLs carry filters; TanStack Query manages server state/cancellation; comparison
selection uses bounded localStorage. The homepage features three photographic GLB
approximations, with 2500ms autoplay and a 500ms slide, manual rotation and pause.
Reduced-motion mode uses manual static photos; model failures fall back to photos.
They are not scanned factory CAD. Original photography and exact color identities
remain preserved. Motion/Three.js are progressive enhancements; chunk size and
steep-angle texture distortion remain tradeoffs.

## Security and operations

Implemented controls include parameterized SQL, typed bounds/sort allowlists,
bounded request bodies/queries, explicit CORS, owner-bound anonymous AI cookies,
protected admin sessions/CSRF, provider admission/call/concurrency/time budgets,
no automatic paid retries, and reviewed retailer URL/source-fetch protections.
No prompt instruction is an authorization boundary. External tracing is disabled;
internal content-free stage traces keep usage unknown when it is not reported.

The in-process IP limiter is intended for a single API process; shared/edge limiting
and deliberately trusted proxy configuration are needed for replicated hosting.
Non-root containers, private networks, persistent DB volume and Nginx headers are
configured but not verified in an actual public deployment. Local PostgreSQL/API/
browser execution and private snapshot recovery are the tested reference environment.

Independent human relevance labels, current full live-model quality, broader fresh
Iranian buying coverage, public TLS/container/load checks and encrypted off-host
recovery remain open. [Current eval metadata](eval-current.md) is generated from
runtime selection; passing free contracts is not a model-accuracy claim.
