# راد · RAD — lightweight reviewer demo

Persian RTL shoe discovery, comparison and a bounded AI advisor.
React19 + TypeScript + Vite, FastAPI + SQLAlchemy, PostgreSQL18/pgvector,
LangGraph and a shared LangChain/Metis adapter.

> **The default branch is the small, self-contained demonstration edition.** It includes
> the catalog snapshot below and **one shared sample shoe photograph**. All shoe
> pictures deliberately show that sample, including the home page, cards, product
> gallery and comparison. It is not the photograph or selected color of each model.
> The full photo library, photo-textured3D models and historical screenshot/video
> files were omitted from this branch to reduce download
> size. Product identities, actual measurements, unknown values and attribution remain.
> Historical documentation images link to their original immutable Git commit.
> A visible Persian notice identifies this edition in the running site.
>
> نسخهٔ سبک برای ارائه: همهٔ عکس‌های کفش، یک عکس نمونه‌اند؛ مشخصات هر مدل جداست.

No existing database, raw dataset archive, paid API key or model download is needed
for browsing, filters, product measurements, anatomy diagrams and comparison.
The AI and text-retrieval prerequisites are explained separately below. This is a
local demonstration, not a production deployment or a claim that every AI gate passed.

## 1. Clone the repository

Install Git first. The ordinary repository URL opens this edition; no branch selection
is needed. Clone only the latest revision to avoid downloading historical photographs
from older commits.

```sh
git clone --depth 1 --single-branch https://github.com/am-ma-karami/torob-sneakers-technical-project.git rad-demo
cd rad-demo
```

Choose **Docker** or **native macOS** below. Use a fresh directory; never copy your
private production environment or restore its full database into this public demo.

## 2A. Docker route

Prerequisites: Python3 (only its standard library is used to configure this route),
Docker Desktop/Engine running, and Docker Compose v2. First installation needs
internet access to download containers, Python packages and Node packages.

```sh
# macOS/Linux; on Windows PowerShell use: py -3 scripts/demo.py configure
python3 scripts/demo.py configure
docker compose -f compose.demo.yaml up --build -d
```

Open **http://127.0.0.1:8080**. Initial builds may take several minutes. Readiness:

```sh
docker compose -f compose.demo.yaml ps
docker compose -f compose.demo.yaml logs seed backend
curl --fail http://127.0.0.1:8080/api/ready
```

Startup waits for PostgreSQL, runs the forward migrations and loads the bundled
snapshot **before** the API starts. The importer refuses an occupied non-demo database;
repeating it on the same demo reports `already_loaded` and preserves observations.
Only the web port is bound to loopback; database and API stay inside Compose.
This uses the separate `rad-shoes-public-demo` project and `demo_postgres_data` volume,
not the full application's database volume. Do not mix in `compose.yaml`.

Stop and restart without losing data:

```sh
docker compose -f compose.demo.yaml down
docker compose -f compose.demo.yaml up -d
```

Do **not** add `--volumes`: that deletes this demo's saved data. Changing the generated
password later does not change an already initialized PostgreSQL password.
Docker configuration is included; see the verification section for execution limits.

## 2B. Native macOS route — Apple Silicon or Intel

Prerequisites: [Homebrew](https://brew.sh/), Python3.11, Node22.12+ and PostgreSQL18
with the **server-side** pgvector extension. Installation references:
[PostgreSQL18](https://formulae.brew.sh/formula/postgresql@18),
[pgvector](https://formulae.brew.sh/formula/pgvector).

```sh
brew install python@3.11 node@22 postgresql@18 pgvector
export PATH="$(brew --prefix python@3.11)/bin:$(brew --prefix node@22)/bin:$(brew --prefix postgresql@18)/bin:$PATH"
python3.11 --version
node --version
pg_ctl --version
# The server extension must exist before Alembic migration005:
test -f "$(pg_config --sharedir)/extension/vector.control"
```

If Homebrew requests Apple Command Line Tools on a fresh Mac, run `xcode-select --install`
and complete the installer before continuing. Install exactly the locked application
dependencies, not the optional heavy ML stack:

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
npm --prefix frontend ci
```

Create fresh private local credentials, initialize the dedicated cluster, migrate
and load the supplied catalog. The configure command **refuses to overwrite** an
existing `.env`; there are no shared/default login passwords in the repository.

```sh
python scripts/demo.py configure
python scripts/demo.py database
alembic upgrade head
python -m app.importers.public_demo --check
python -m app.importers.public_demo
python scripts/doctor.py --database
```

The native cluster is `.local/demo-postgres`, loopback port55433, database `rad_demo`.
It is independent of the original application's cluster/port55432. An occupied port,
partial cluster or mismatched major version is refused rather than replaced.
No system-wide database service or automatic source updater is installed.

Start the API in terminal1, from `rad-demo`:

```sh
source .venv/bin/activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Start the web app in terminal2, from the **same directory**:

```sh
export PATH="$(brew --prefix node@22)/bin:$PATH"
npm --prefix frontend run dev
```

Open **http://127.0.0.1:5173**. The frontend proxies API requests to port8000.
Readiness should report1167 shoes; semantic status is `unchecked` until optional
query encoders are installed. This is expected in the no-model preview.

```sh
curl --fail http://127.0.0.1:8000/api/ready
curl --fail 'http://127.0.0.1:8000/api/catalog?page_size=1'
```

If another application already uses8000/5173, keep it running and use the explicit
alternate ports instead. In terminal1:

```sh
source .venv/bin/activate
CORS_ORIGINS='["http://127.0.0.1:5175"]' python -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --no-proxy-headers
```

In terminal2, from the same directory:

```sh
export PATH="$(brew --prefix node@22)/bin:$PATH"
API_PROXY_TARGET=http://127.0.0.1:8002 npm --prefix frontend run dev -- --host 127.0.0.1 --port 5175
```

Open **http://127.0.0.1:5175** and probe
`curl --fail http://127.0.0.1:8002/api/ready`. These overrides apply only to those
processes; the existing application and private configuration remain unchanged.

Stop each foreground app with Ctrl+C. Stop only the native **demo** cluster:

```sh
pg_ctl -D .local/demo-postgres stop
```

Next time, run `python scripts/demo.py database`, then restart the two servers.
Do not rerun initialization or delete a volume to fix a connection error.

## Included data and its limits

`demo/catalog.json.gz` is versioned, compressed JSON: about**6.5MiB**. It preserves
nested provenance, nulls and numeric units without CSV flattening or a Parquet/Pandas
runtime dependency. `demo/manifest.json` records its hash, byte size and row counts.
Import checks the checksum, format, identities, units and vector dimensions first.
It is a data file, not executable SQL or a PostgreSQL backup.

| Included snapshot | Count |
| --- | ---: |
| Canonical shoe models | 1167 |
| Sourced measurements | 27048 |
| Colorway metadata, without color photos | 3845 |
| Public historical retailer listings with clean URLs | 3423 |
| Pinned E5 text vectors,384 dimensions | 1167 |
| Application shoe photographs | 1 shared sample |

All original models are present. Query-bearing retailer redirects/tracking links
were omitted, not rewritten into guessed product links. Seller evidence history,
full price-observation history, accounts, sessions, visitor data, prompts, traces,
evaluation history, raw source archives, image/CLIP vectors and model weights are
not included. The original full-photo code remains on `design/ui-polish-20261208-040055`;
`codex/backup-default-before-lightweight-20261222` preserves the previous default tip.
The full database-transfer tool is for authorized private recovery;
never publish its dump as a replacement for this reviewed public fixture.

**Prices and stock are dated observations, not live promises.** Capture/expiry times
are preserved; import does not make old observations fresh. Missing exchange rates,
stock, sizes and authenticity evidence stay unknown. Quality-evidence panels have
no copied seller-evidence history in this edition. No crawler, paid evaluation,
exchange-rate refresh or image refresh runs automatically in this demo.
The bundled E5 vectors represent product text; the shared sample image is never
embedded as the real photograph of every model. See [sample attribution](demo/image-attribution.json).

## Optional AI advisor and semantic retrieval

The catalog and typed finder work without an API key. Natural-language model
understanding and generated explanations require **your own** Metis key. No key is
included and no paid request is made just by installing the demo.

1. Set `METIS_API_KEY` in your private `.env`; never put it in a frontend variable.
2. Restart the native API, or recreate the Docker backend:

```sh
docker compose -f compose.demo.yaml up -d --force-recreate backend
```

3. Use **کفش من → مشاور هوشمند**. Requests use bounded model calls and validated
proposals; SQL controls mandatory filters, Python ranks results and catalog facts
control claims. Without a working key, the interface uses its bounded fallback.
A fallback is not proof of actual model connectivity or quality.

Text retrieval additionally needs the pinned local E5 query encoder. The product
vectors are already bundled; do not generate image vectors from the sample photo.
For the **native** route, explicitly install and prepare the optional public weights:

```sh
source .venv/bin/activate
python -m pip install -r requirements-embeddings.lock
python -m app.embeddings.text --prepare-model
# Restart the native API after preparation.
```

This downloads a substantial ML runtime/model, independent of the6.5MiB catalog.
It calls no paid inference API. Basic browsing does not need it. Keep
`SEMANTIC_REQUIRED=false` in this text-only demonstration: full production readiness
expects both E5 and CLIP, while appearance search and3D product reconstruction are
intentionally outside the single-photo demo. The Docker quick start does not install
these optional weights or ML packages. Full model-serving/transfer procedures are
in [setup](docs/setup.md) and [embedding documentation](docs/embeddings.md).

## Optional admin and free evaluations

No public demo admin account is bundled. Create your own locally; the command
prompts privately for a password of at least12 characters:

```sh
# Native; virtual environment active:
python -m app.admin --username admin
# Or Docker; use an interactive terminal:
docker compose -f compose.demo.yaml exec backend python -m app.admin --username admin
```

Open `/admin` on your local web address. Free contract evaluations require no model
key. Live model evaluation needs an explicit admin call cap and may incur costs;
never enable it in ordinary CI. The current full corrected live-quality gate remains
open; see [recorded verification](docs/verification-2026-12-20.md).

## Tests and checks

From the native environment with the demo PostgreSQL running:

```sh
python -m pytest
npm --prefix frontend test
npm --prefix frontend run lint
npm --prefix frontend run build
python scripts/check_architecture.py
python scripts/check_staged_secrets.py --worktree
python scripts/eval_reference.py --check
```

Backend tests use new disposable schemas and refuse unsafe production targets.
They block real model clients; optional ML-only tests may need the optional lockfile.
Browser tests are separate; with the native API and web app running, install Chromium
and run the explicit demo journeys:

```sh
cd frontend
PLAYWRIGHT_BROWSERS_PATH=../.local/playwright npm exec -- playwright install chromium
npm run test:e2e:demo
```

The full-photo journeys remain for the original edition; this edition’s CI runs the
demo profile. It does not silently count those different journeys as full-edition
coverage. Do not run live-provider cases without
explicitly budgeting them. See [development harness](docs/development-harness.md).

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Site refuses connection | Both native servers must stay running; for Docker inspect `ps` and `logs seed backend`. |
| `vector` extension missing | Install pgvector for the actual PostgreSQL18 server, not just its Python package; check `pg_config`. |
| Empty catalog | Run migrations and the **public_demo** importer; the old raw-archive importer is not the demo bootstrap. |
| Import refuses existing data | Use this separate demo database. Do not delete or overwrite another catalog. |
| `.env` already exists | Its contents were preserved. Inspect it or use a fresh checkout; do not overwrite a private environment. |
| Image is the same everywhere | Intentional lightweight sample, identified in the page banner. |
| Price expired or authenticity unknown | This fixture preserves historical observations and excludes seller-evidence history; it does not invent fresh stock or authenticity. |
| Advisor cannot generate an answer | Check your own Metis key, budget/network and backend logs. Basic catalog/filter search still works. |
| Semantic status unchecked | Expected without optional local query weights; it is not full semantic readiness. |
| Ports already used | Stop the intended conflicting dev process or use a fresh isolated host; do not kill an unrelated database. |

## Architecture, sources and verification

[Architecture](docs/architecture.md) · [AI/agentic engineering](docs/agentic-engineering.md)
· [Development process](docs/development-harness.md) · [Eval definitions](docs/eval-current.md)
· [Private database recovery](docs/database-operations.md).

Source attribution remains per record: RunRepeat laboratory measurements/review facts,
ShoeGeometry geometry data ([CC BY4.0](https://shoegeometry.com/data)) and SoleHunt
public data ([CC BY4.0](https://solehunt.app/data)). These sources are not blanket
licenses for unrelated photography. The shared sample is credited separately;
font notices remain at `/font-licenses.txt`. Public measurement citations remain links
for provenance; their image files are not included or fetched as product photos. Anatomy SVGs are schematic, not factory CAD.

The earlier system and live-model reports describe their dated source/data versions;
they do not certify this new lightweight edition. Fresh demo verification results
and remaining execution limits are recorded in [the demo guide](docs/public-demo.md).
