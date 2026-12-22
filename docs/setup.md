# Reproducing setup

**Default public lightweight edition:** follow the complete [clone-to-run README](../README.md).
It contains a reviewed compressed product snapshot and one sample image. The raw
archive/private database and full image/model-serving procedures below apply to
the original full-data edition, not the public-demo bootstrap.

Use Python 3.11+, Node 22.12+ and PostgreSQL with `pg_trgm` and `vector` (pgvector). Install the server extension before migration 005; the Python pgvector package alone is insufficient. Keep all development inside this repository. Dependency versions are locked in `requirements.lock` and `frontend/package-lock.json`; optional local CLIP inference uses `requirements-embeddings.lock`. Native/system libraries and container image minor tags can still change; pin image digests for release-grade reproducibility. See [embedding setup and refresh](embeddings.md).

## Existing collected database on another computer

For the current catalog, collected seller evidence/history, evaluations and stored
embeddings, follow [database persistence and transfer](database-operations.md).
Git pull contains no live database. Use a private full backup/restore or a shared
private PostgreSQL server. Do not re-import raw JSON to reconstruct collected data.
A fresh database-only Docker preview is available with `make db-start`;
`make db-backup` and `make db-restore` handle safe transfer.

## Data provision

Obtain the prepared dataset from its provider. The raw dataset is intentionally not in Git. All 13 original filenames are specifically ignored, including archives, compact CSV, JSON and audit files. Copy files without modifying the originals:

```sh
.venv/bin/python scripts/copy_datasets.py "/path/to/supplied/merged"
python3 scripts/verify_datasets.py
```

The copy helper preflights all existing destination files by checksum and refuses differing content before copying. It verifies byte counts and SHA-256 after copy and writes `.local/dataset-copy-report.json`. The verification helper checks the supplied snapshot against the committed manifest. Different future snapshots should be reviewed and receive a new manifest, rather than bypassing a checksum mismatch.

The importer requires `shoes-ui.json`, `visualization-data.json`, and `source-records.jsonl` at `DATA_DIR`. The remaining files support audit and schema interpretation. It does not read the original Documents directory. There is no web import/admin endpoint.

## Environment and PostgreSQL

Create `.env` from `.env.example` only if it does not already exist. Never overwrite another developer's environment. Use `postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE`. Keep credentials out of shell arguments/logs. The prepared local environment uses a random private password and a dedicated local cluster. On a fresh macOS installation with PostgreSQL tools available, the following initializes a project-local cluster using the private `.env` password without echoing it:

```sh
.venv/bin/python scripts/init_local_cluster.py
```

That helper refuses to replace an existing cluster, initializes SCRAM authentication and binds loopback port 55432. It requires a matching `.env` DATABASE_URL for user `rad` and the dedicated local database. For an existing external PostgreSQL server, skip cluster initialization, create the database through your normal administration process, then run migrations.

```sh
.venv/bin/alembic upgrade head
.venv/bin/python -m app.importers.catalog --demo   # four representative models for a first preview
.venv/bin/python -m app.importers.catalog          # complete catalog
```

Import reports are written to `.local/import-report.json`. Re-import is atomic and idempotent. A normal first complete import creates 1167 records; a second complete import reports 1167 updates and no new IDs. Raw JSONB archive storage intentionally costs more database space in exchange for auditability.

Run `make backend` and `make frontend` in separate terminals. Vite proxies `/api` to local FastAPI. URLs, filtering and comparisons work without a login. To use another API port, set `API_PROXY_TARGET` when starting Vite. CORS origins are explicitly configured through JSON-valued `CORS_ORIGINS`.

## Docker execution

Before a production start, follow [HTTP/security setup](http-security.md): provision
a separate DML-only API role, set `RUNTIME_DATABASE_URL`, exact HTTPS `CORS_ORIGINS`,
secure cookies and private hash/proxy secrets. Compose uses a separate migration
identity. Owner/superuser runtime connections now fail production startup. For a
loopback-only Docker preview, explicitly select `ENVIRONMENT=development`, local8080
origins and non-secure local cookies; do not expose that preview publicly.

The compose default starts db, backend and frontend. The backend waits for PostgreSQL health, migrates, then starts the API. Its liveness health check enables the frontend and import job; catalog readiness stays empty until data is imported. After `docker compose up --build -d`, run `docker compose --profile tools run --rm importer`. Imports do not run on every API startup. There is no public database port or import API. No raw archive is baked into images.

Backend runs as UID 10001. Frontend uses an unprivileged Nginx image on port 8080. PostgreSQL uses the pgvector PostgreSQL 18 image and a persistent volume. Existing volumes from the former Alpine image require a reviewed logical backup/restore into a separate compatible volume; don't switch their base image blindly. `docker compose down` preserves the database volume; do not add `--volumes` unless intentionally deleting development data. The compose database is distinct from the host project-local PostgreSQL cluster. Optional offline embeddings are run separately; HTTP workers don't download model weights.

## Design tools and credentials

Install UI UX Pro Max within this root using `npx --yes ui-ux-pro-max-cli@latest init --ai codex`. [Tooling status](tooling.md) explains actual usage and how to launch a new Codex process with the private 21st environment variable. Neither tool is required to run the shoe catalog.

## Release fixes: semantic serving, page gateway and refresh maintenance

The default backend image now installs both existing lockfiles, including the
local query encoders. It does **not** download weights during HTTP requests.
Prepare a model-only artifact from a working pinned local cache before Compose:

```sh
make semantic-check
make semantic-export
# On a disk-constrained local machine, same-filesystem read-only serving only:
make semantic-export ARGS='--link'
```

Export requires a **new** `.local/semantic-runtime` directory; it never replaces an
existing artifact. Only pinned model snapshots and E5 assets are exported, with a
SHA-256 manifest; photos, database contents, credentials and raw datasets stay out.
The default copy checks free space first and publishes atomically. Make also prepares
readable directories/files for the rootless serving UID; a private hardlinked source
asset is copied to a new export inode before adjusting its export permission. `--link` shares
inodes with the source cache: never edit either set of weights; inference only
reads them. Copy the completed artifact to the deployment host when needed and set
`SEMANTIC_MODEL_DIR` to its path. Compose mounts it read-only and refuses to create
an empty source directory. Retain the previous artifact for rollback.

Compose sets `SEMANTIC_REQUIRED=true`: startup verifies checksums, pinned descriptors
and real E5/CLIP query encoding before accepting traffic. `/api/health` is liveness;
`/api/ready` adds semantic readiness and rejects an uninitialized required encoder.
This verifies local query capability, not live Metis quality or current store stock.
Local API users can set `EMBEDDING_CACHE_DIR` to another prepared model directory;
ordinary offline ingestion keeps its original cache and never needs re-embedding.

The API image builds the SPA shell from the same frontend lock/source as the web
image. Nginx serves static assets and forwards HTML entry points to the page gateway;
product titles/descriptions and 404/noindex come from catalog identity. Publish API
and frontend from the **same checkout** to keep hashed script names compatible.
Set `PUBLIC_SITE_URL` to one of the configured HTTPS CORS origins, or the first CORS
origin is used. `/robots.txt` and `/sitemap.xml` are explicit text/XML endpoints;
admin/finder/comparison are excluded from indexing. The body remains a client-rendered
SPA; this change adds metadata/status serving, not full product SSR.

A read-only smoke gate for a separately authorized HTTPS staging deployment is:

```sh
make release-smoke ARGS='--base-url https://YOUR-DOMAIN --product adidas-adizero-evo-sl'
```

It verifies trusted TLS, readiness, security headers, actual product metadata,
404/noindex and sitemap/robots. It does not log in, send messages, mutate data or
call a model. It does not certify DB permissions, backups, load capacity or model
quality; keep the deployment checks in `http-security.md` too. No Docker/TLS staging
execution is claimed by this local implementation task.

After reviewing refresh captures/identity and authorizing ongoing source writes,
operators may explicitly enable persistent bounded maintenance:

```sh
docker compose --profile maintenance up -d store-refresh
```

This opt-in service uses the DML-only URL, a persistent private state volume, no model
key and at most100 reviewed due listings/hour. Failed sources rotate behind untouched
listings instead of starving the catalog. Changed identities/ambiguous prices still
require review and never become invented stock. Restart preserves the attempt queue.
The profile is not enabled by ordinary `compose up`; no new standing local worker was
started by the fixes. A refresh attempt is not evidence that a seller has no product.

The generation timeout is now30s for GroundedDraft only; intent/routing retain15s
and all provider retries remain0. Nginx's API read timeout is90s. Timeouts still return
bounded fallback and retain usable search cards, never automatic re-billing.
