# راد · RAD — footwear, understood

Current AI implementation and checks: [five-stage reliability delivery](docs/ai-reliability.md), including E5 text retrieval, CLIP appearance, deferred explanations and AI budgets.

A working Persian/RTL footwear discovery and comparison application, now using the Glass Studio dark glass interface. React 19 + TypeScript + Vite + TanStack Query + Motion; FastAPI + PostgreSQL + SQLAlchemy + Alembic + Pydantic Settings. No account is needed to browse or compare.

**Local application:** <http://127.0.0.1:5173> · **API readiness:** <http://127.0.0.1:8000/api/ready> · **Development API docs:** <http://127.0.0.1:8000/api/docs>

The catalog contains all **1167** original models, **27048** measurements and **3845** verified colorway records. Retailer storage keeps **13070** listings: **4824** dated catalog offers, **7551** accepted original CSV store links, **641** reviewed domestic crawl links and **54** reviewed Iranian discovery links. The original CSV includes **277** explicitly unpriced entries. Imported data is in PostgreSQL; the browser never downloads the raw archive. Exact generations and variants retain their identity.

- Debounced Persian/English search with aliases, server pagination, disjunctive multi-select facets, numeric ranges and shareable URLs.
- Category and brand directories, real product photography, verified color galleries, with stale retailer offers retained internally and removed from the interface.
- Custom parameterized SVG anatomy: assembled, exploded, side profile and internal fit; mouse/touch/keyboard layer selection, internal provenance and data-based mode availability.
- Up to four shoes in a persistent comparison tray; shareable comparison, color selection, differences-only and expandable technical groups.
- Preference discovery with transparent activity/width/weight/cushion rules; source scores and measurement methods stay separate.
- A focused home with four real featured shoes; dedicated `/shoes`, `/shoes/:slug`, `/compare`, `/finder`, `/brands`, `/categories` and `/about` pages.
- Native scroll, Motion and CSS interactions with reduced-motion support, responsive filters and horizontally contained mobile comparison.

The opening rotates four photo-textured GLBs. Wheel distance or finger travel directly controls the angle. After a full revolution, continued input slides the next model into view. The shapes are reconstructed from catalog silhouettes and use photographs of the same colorway for surface detail. The [photo manifest](frontend/src/components/shoe-studio/photos.json) records the exact assets and their sources. The [previous 3D prototype](docs/3d-intro/delivery.md) is documented separately.

## Run locally

From this existing folder (do not create a nested checkout):

```sh
cd /path/to/your/checkout
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip install --no-deps -e .
npm --prefix frontend ci
```

Keep the existing ignored `.env`. On another machine, copy `.env.example` to `.env`, choose private database credentials, and point `DATABASE_URL` at a PostgreSQL database. `DATA_DIR=.` resolves against this repository root. Supply the ignored raw dataset files in the root; see [setup](docs/setup.md) and [data contract](docs/data-contract.md).

The project-local PostgreSQL cluster prepared on this machine is under `.local/postgres`, on port **55432**. If it is stopped:

```sh
pg_ctl -D .local/postgres -l .local/postgres.log -o '-p 55432 -h 127.0.0.1 -k /tmp' start
```

Apply migrations and import:

Migration 005 requires the pgvector server extension to be installed first; see [embedding setup](docs/embeddings.md).

```sh
.venv/bin/alembic upgrade head
.venv/bin/python -m app.importers.catalog
```

In two terminals, run `make backend` and `make frontend`. Open <http://127.0.0.1:5173>. The services started for this implementation are already serving that URL while the local development environment remains running. Stop a foreground dev server with Ctrl+C. Stop only the project cluster using `pg_ctl -D .local/postgres stop`.

## Docker

Docker/Compose files are included. Set a private URL-safe `POSTGRES_PASSWORD` in `.env`, then:

```sh
docker compose up --build -d
docker compose --profile tools run --rm importer
```

Open <http://127.0.0.1:8080>. PostgreSQL has a persistent named volume and no published port; backend is internal; frontend binds only loopback. Startup migrates before serving. Import is an explicit CLI service with three read-only dataset-file mounts; archives are excluded from images. `/api/health` is liveness; `/api/ready` verifies nonempty catalog readiness. `docker compose down` keeps the data volume. Docker was not installed on this host, so container execution is not claimed as tested; local PostgreSQL/API/React execution is verified.

## Checks

```sh
make lint
make test
make build
```

Browser tests are separate from `make test`: run `make test-e2e` against isolated local backend/frontend servers. Live-provider cases are excluded by default and have an additional per-test opt-in guard. Install the project-local test browser once:

```sh
cd frontend
PLAYWRIGHT_BROWSERS_PATH=../.local/playwright npm exec -- playwright install chromium
npm run test:e2e
```

Use `make doctor`, `make architecture`, `make secrets` and `make eval-offline` for safe diagnostics, enforced boundaries and free AI contracts. See the [documentation index](docs/index.md) and [development workflow/Definition of Done](docs/development-harness.md).

Backend tests use explicitly created temporary PostgreSQL schemas and four small, credited fixtures; no raw archive is needed in CI. PostgreSQL must allow schema creation and have `pg_trgm` and `vector` available. `TEST_DATABASE_URL` can target a dedicated test database. The test suite checks its schema before inserting fixture data.

[Verification results](docs/verification.md) · [Screenshots](docs/screenshots.md) · [Design system](docs/design-system.md) · [Tool status](docs/tooling.md) · [Security and tradeoffs](docs/architecture.md)

## Sources

RunRepeat laboratory measurements, supplied review excerpts and externally hosted product photography are credited on the discreet About/credits page; per-record provenance remains internal. ShoeGeometry (2026), Running-shoe geometry dataset, version 2026-11-14, [CC BY 4.0](https://shoegeometry.com/data). [SoleHunt public data](https://solehunt.app/data), CC BY 4.0. Diagram adaptations are schematic, not factory CAD. Font redistribution notices ship at `/font-licenses.txt`.

Development branch: check `git branch --show-current` and its configured upstream before working. Commits preserve the existing primary author and include the requested co-author. No push, public deployment or merge is part of this delivery.

Retailer ingestion, stock freshness, source mappings and paginated offer API: [commerce backend contract](docs/commerce-backend.md). New retailer data and storefront UI remain a separate step.

Domestic/foreign store links and sourced toman conversion: [store prices and refresh instructions](docs/store-links.md). Product pages show the supplied CSV listings with their original price, converted amount and rate source/time.

Nine domestic crawl packages and reviewed exact-model imports: [domestic crawl workflow](docs/domestic-crawls.md). [Iranian coverage review](docs/iran-coverage.md) added 54 links for 52 previously uncovered models. There are now **871** domestic listings covering **348** models. The Allsport package remains pending because stock and product identity/originality are unresolved; its 6727 rows are not purchase offers.

Admin store view/click analytics and private account setup: [admin panel](docs/admin-panel.md). Open `/admin`; counts start when tracking is enabled and are unique by browser, shoe and store.

Offline [CLIP embeddings](docs/embeddings.md): all **1167** canonical products now have separate 512-dimensional primary-photo and specification vectors in pgvector (**2334** total). Use `make embeddings-status` to inspect stored counts or `make embeddings` to resume/update. Model inference is optional and local; the shared search engine reuses these vectors.

[Hybrid search and recommendations](docs/hybrid-search.md): `POST /api/search` merges typed criteria and validated Metis intent, applies mandatory SQL filters, then ranks eligible products using evidence-based preferences and CLIP similarity. The catalog search UI remains on its existing endpoint. Provider credentials are backend-only.

[My shoe](http://127.0.0.1:5173/finder) uses the [shared recommendation engine](docs/hybrid-search.md): typed hard filters, soft preferences and validated text intent produce up to 9 comparable cards through one submit. Manual-only search needs no AI call.


[Conversational shoe advisor](docs/conversational-advisor.md): the middle advisor
card on `/finder` clarifies needs, preserves constraints, asks for confirmation and
returns nine comparable products. LangChain/Metis GPT-6 Luna and a LangGraph workflow
reuse the existing deterministic search. Apply migration006 after installing updated
`requirements.lock`; anonymous conversations expire after24h.

[Evidence-grounded conversational RAG](docs/agentic-rag.md): the advisor now answers
questions and comparisons about current/previous results, supports scoped refinements
and similar-but-lighter requests, and links claims to actual products. SQL/ranking
remain authoritative; invalid model answers use deterministic evidence. The
[retrieval experiment](docs/retrieval-benchmark.json) supports gated name matching;
Multilingual E5-small is the deployed independent text channel; existing CLIP image/text vectors remain available and separate.

AI evaluation experiments: [LLMOps admin panel, dataset card and operating guide](docs/llmops-evaluations.md). Choose the target and frozen regression suite to compare a task-balanced quality score /100, exact per-case criteria, latency and usage against a compatible baseline. Live Metis evaluations require an admin click and explicit call cap; automatic checks use no provider API.

Measured eval/system validation: [2026-11-30 judge audit and real-model results](docs/evaluation-validation-2026-11-30.json), including corrupted-output tests, reference corrections, fresh versus replayed results and unknown timeout usage. [2026-11-29 results](docs/evaluation-validation-2026-11-29.json) remain available as historical measurements.
