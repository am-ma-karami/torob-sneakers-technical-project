# Development harness and Definition of Done

Use `MEMORY.md` first, then `docs/index.md`. This document describes the executable
workflow; it does not grant filesystem, deployment, paid-call or Git permissions.

## Commands

Run from the checkout root; no machine-specific absolute paths are required.

| Command | Behavior / prerequisite |
| --- | --- |
| `make setup` | Create missing venv, install locked Python/frontend dependencies; network required, never overwrites `.env` |
| `make doctor` | Read-only configuration/dependency/asset diagnostics, zero AI/network requests |
| `make db-start`, `make db-stop` | Database-only Docker preview with persistent volume and loopback port; native PG users keep their existing cluster |
| `make db-backup`, `make db-verify`, `make db-restore` | Private full snapshots and explicit empty-target recovery; see [database operations](database-operations.md) |
| `make test-database-tools` | Isolated backup/restore guard tests, no DB/provider needed; also collected by default pytest |
| `make doctor-db` | Additionally read the configured DB/head/catalog; no migration/import |
| `make dataset-quality` | Read-only Iranian source populations/refresh priorities/model counts; no source fetch, model call, import or embedding write |
| `make refresh-store-prices ARGS='...'` | Bounded existing-listing source fetch; dry run by default, explicit `--apply`; new private `.local` output required; `--repeat-hours` optionally runs a local due-only process; see [commerce operations](commerce-data-2026-12-07.md) |
| `make health` | Read running loopback API liveness/readiness; never invokes the LLM |
| `make backend`, `make frontend` | Loopback development servers; existing DB/config required |
| `make migrate` | Explicit Alembic upgrade; inspect target, migration chain and backup first |
| `make import` | Explicit data-writing import; separate from setup/health/tests |
| `make architecture` | AST import boundaries; five named legacy presentation adapters remain debt |
| `make secrets` | Scan Git-visible working files, including untracked files, without echoing values |
| `make lint` | Ruff, mypy, ESLint and TypeScript |
| `make test` | Backend/service/unit tests and frontend unit tests; no browser/live model dependency |
| `make test-e2e ARGS='--project=desktop --project=mobile --trace=off'` | Separate loopback browser tests; requires local fixture services; `@live` excluded |
| `make build` | TypeScript/Vite production assets |
| `make eval-offline` | Free regression contract eval; recovers expired leases without resuming paid work, refuses active queues, executes only its own contract run |
| `make eval-offline-all` | All current free contracts, including development/holdout; no paid targets. CI runs this full scope. |
| `make eval-live` | Prints protected admin URL; creates no run. Operator selects live/cap/profile in panel |
| `make check` | Architecture, secrets, lint, unit/service tests and build; browser/eval kept explicit |

Backend test fixtures validate the target before creating an engine/schema: production
mode is rejected; default must be loopback PostgreSQL; an explicit remote/container
target requires a test-named DB. Each store uses a fresh `rad_test_<random>` schema,
verifies emptiness/current_schema and cleans up only that schema. A mislabeled
production DB behind a loopback tunnel is not distinguishable automatically: use
separate least-privilege development credentials, not production credentials.

Pytest blocks the real model constructor. Individual tests may explicitly replace it
with a fake, not enable paid mode. Production code has one allowed provider adapter;
AST checks prevent new direct clients elsewhere. Existing live browser journeys are
preserved with both config and per-test opt-in. Prefer the admin evaluator's durable
call cap rather than ad hoc live browser testing. Never enable live tests in CI.

## Scoped feedback loop

1. Read memory/instructions, inspect Git/upstream and preserve other edits/staging.
2. Select relevant modules through the index. Inspect actual code and a prior result.
3. For a defect, write an isolated reproduction and observe it fail.
4. Make a focused implementation change; keep SQL/ranking/IDs outside LLM control.
5. Run affected tests, diagnose failures, then broaden only for actual regression risk.
6. AI changes: run free eval contracts; request a separately budgeted live run only if
   actual model behavior needs verification. Never infer live quality from mocks.
7. Inspect final diff, secrets and architectural contracts. Update documentation and
   MEMORY with actual commands, results, limitations and a resume point if interrupted.
8. Commit/push/deploy only when explicitly authorized. Recover attribution from Git.

## Definition of Done

The requested behavior and appropriate input/output/error paths are implemented;
new defects have regressions; scoped checks pass; no unrelated edits were discarded;
no credentials/raw data were added; docs/memory reflect reality. Explain any unrun
check instead of marking it passed. A change to prompts, graph, ranking or state also
preserves mandatory constraints, owner/version/idempotency boundaries, grounded
claims, call budgets and clear fallbacks. Gold changes need semantic justification
and versioned snapshots, not a desire for a green score. Keep consumed failure
families out of held-out claims and distinguish focused runs from full evaluations.

## Diagnostics and operations

Every normal API response has a server-generated `X-Request-ID`. `rad.harness` emits
bounded JSON stage events with that ID, safe stage/category/count/timing fields,
prompt hash and reported token counts. It never includes raw prompts/messages,
query text, cookies or peer/session secrets. Supplied request IDs are ignored.
`AI_DIAGNOSTICS_ENABLED=false` disables stdout diagnostic events; bounded in-memory collection and quotas remain active. `AI_OBSERVABILITY_ENABLED=false` independently disables trace persistence.
Events are capped at128/request. Cache-hit encoder calls may omit the inner miss-only
stage; overall request/retrieval timings still apply. Correlation is a troubleshooting
identifier, not an authorization credential. Protected aggregate AI analytics remain; migration010 now adds a separate bounded
per-stage trace store and protected admin observability module. See
[agent-observability.md](agent-observability.md) for precise KPI populations, retention,
manual gold and the separation between telemetry correctness and model quality.

`AI_INPUT_TOKEN_BUDGET` is a conservative UTF-8 upper bound for the full text prompt,
including system/schema and envelope reserve. It is not a tokenizer-derived estimate
or billed usage; no tokenizer download is required. Actual provider usage stays
separate. The bound assumes byte-tokenized text; unobserved provider-side wrapper
tokens are not verified by the envelope reserve. The visible UTF-8 prompt is strictly
bounded, but this is not a guarantee of total billed input tokens for every provider
alias. Output caps, timeout, concurrency and operation-call caps are configurable.
The constructor is inside provider admission, so blocked operations cannot initialize
an unintended provider path. No automatic retry of uncertain paid operations.

Production startup requires a private AI hash secret, secure session cookies and
explicit CORS origins. Compose defaults remain production, with secure cookies by
default; for HTTP-only loopback previews explicitly choose development mode and
insecure cookies. Public production requires HTTPS and reviewed origins. Docker
execution, HTTPS/proxy deployment, branch protection and production load remain
external checks, not inferred from local tests. See [agentic engineering](agentic-engineering.md)
for the distinction between the coding-agent process and the product's bounded agent.

For backups use the full private snapshot and explicit empty-target restore workflow
in [database operations](database-operations.md). The December17 native PostgreSQL
restore drill matched all35 tables/content digests at migration013; this is local
recovery evidence, not proof of encrypted off-host or production disaster recovery.
Never print passwords or use destructive restore flags against the live database.
