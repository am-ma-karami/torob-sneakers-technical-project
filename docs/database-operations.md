# Durable database and transfer between computers

The default public-demo edition contains a reviewed product-only compressed fixture
and E5 text vectors; see its [README](../README.md). This guide transfers the full
private collected database. Git contains no live PostgreSQL database, seller
evidence/history, eval/trace records, credentials or raw imports. `git pull` updates code, not PostgreSQL. Re-importing the
original JSON does not reproduce subsequent data collection.

## Quick transfer between already configured computers

Run commands from the repository root in the active project virtual environment.
These direct commands also work when `make` is unavailable. On the destination,
first fetch/check out the same published branch or commit as the source, then
prepare the documented Python/Node environment. Pulling a different branch does
not install this transfer tool or the matching migrations.

1. On the authoritative source, run `python scripts/database.py backup`. Keep the
   newly printed bundle directory with **both** `database.dump` and `manifest.json`.
2. Copy that entire directory privately to the destination. Do not send `.env` or
   commit the dump. A full backup contains accounts/sessions and private history;
   use it only on an authorized, isolated destination.
3. Prepare PostgreSQL18 with the exact extension versions recorded in the manifest.
   Create an **empty** target database. Before starting the app, importer or Alembic,
   create `.local/restore-target.env` with its owner `DATABASE_URL`; leave an
   unintended `MIGRATION_DATABASE_URL` out. Protect the file with mode600 on Unix.
4. Restore the copied bundle with the command below. Replace `BUNDLE_DIRECTORY`
   with its actual directory name. Existing nonempty databases are refused.

```sh
python scripts/database.py restore .local/backups/BUNDLE_DIRECTORY \
  --target-env-file .local/restore-target.env --confirm-empty
```

5. Point the destination application's private `.env` to that verified database,
   then run `python -m alembic upgrade head` and `python scripts/doctor.py --database`.
   Start the backend/frontend after those checks pass. Existing vectors are restored,
   so do not rerun embedding generation. Query-model binaries are a separate transfer
   described under **Assets and model weights** below.

For simultaneous collection on several computers, prefer one private authoritative
server. Independent restored copies are snapshots and do not synchronize their new
observations. Git push/pull transports neither database contents nor local volumes.

## Choose the data owner

For several people collecting data, use **one authoritative PostgreSQL 18 server**
with pgvector and pg_trgm. Each developer connects through a private network/VPN
or SSH tunnel, with individually issued credentials. Set `DATABASE_URL` in each
private `.env`; use a separate restricted runtime role in production and an owner
identity only for migrations/maintenance. Use TLS `sslmode=verify-full` with the
provider's CA on remote direct connections. Never expose PostgreSQL publicly just
to share development data. Host provisioning and access credentials must come from
your server/provider; this repository cannot create an unspecified remote server.

Local copies are useful for offline development or demos. Their changes **do not
merge automatically**. Transfer from the authoritative machine, and collect new
real data there. A restore replaces nothing: the helper refuses occupied targets.
For eventual zero/low-loss production recovery, add provider-managed point-in-time
recovery/WAL archival and monitor it. A daily logical backup has up to a day's loss.

## Local PostgreSQL that survives application restarts

Already using the native project-local cluster? Keep `.local/postgres` and the
private `.env`. Starting the existing cluster with
`.venv/bin/python scripts/init_local_cluster.py` preserves it. Stop/start the app
without reinitializing PostgreSQL. Do not copy a running cluster directory between
computers or PostgreSQL major versions; use the logical backup below.

For a fresh machine, Docker is an alternative to native PostgreSQL. Install Docker
and PostgreSQL **18 client tools**, prepare the locked Python environment with
`make setup`, and create `.env` if absent. Choose a URL-safe random password with
`python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`. Store it privately
in both settings (the values below are placeholders):

```dotenv
POSTGRES_PASSWORD=YOUR_PRIVATE_PASSWORD
DATABASE_URL=postgresql+psycopg://rad:YOUR_PRIVATE_PASSWORD@127.0.0.1:55432/rad
# When set, database tools prefer MIGRATION_DATABASE_URL. It must name the same
# intended owner/backup target. Leave unset for the host-only preview above.
```

```sh
make db-start
```

This uses `compose.database.yaml` independently of web/model/API secrets. It
starts only PostgreSQL/pgvector with health checks, automatic restart and port
55432 bound only to 127.0.0.1. `make db-stop` stops without deleting data.
The existing full deployment Compose keeps its database unexposed.

Both Compose files use project `rad-shoes`, service `db`, PostgreSQL18 image and
volume `rad-shoes_postgres_data`. That stable identity preserves existing Docker
data when the checkout directory changes. Do not run native PG and Docker on the
same host port. Use `RAD_DATABASE_PORT` and adjust the host URL if necessary.
Do not change the Compose project name when trying to reopen an existing volume.
`POSTGRES_PASSWORD` initializes a new volume only; changing `.env` does not rotate
an existing database password. A Docker volume is durable on **that machine**, not
a cross-computer sync mechanism or an independent backup.

Never use `docker compose down --volumes`, volume prune/removal, initdb or a new
major-version image to troubleshoot a missing database. First inspect which
server/port/database/volume `.env` and Compose are addressing. Use `make doctor-db`.

## Source machine — export the complete collected database

Stop migrations/import jobs during transfer and take a fresh backup. Normal reads
can continue. Tables and their checksums are taken from the same repeatable-read
snapshot passed to `pg_dump`; no source data is changed. Sequence counters can
advance independently during writes, so quiesce writers for an exact cutover.
Use an owner or dedicated full-read backup identity that can read every table,
including RLS-protected tables if any. Do not use a partial runtime reader.

```sh
make db-backup
# A different owner configuration, without exposing passwords in shell arguments:
.venv/bin/python scripts/database.py backup --env-file /private/path/source.env
```

A successful command prints a new private directory under `.local/backups/` with
`database.dump` and `manifest.json`. The custom archive contains all schemas/data,
constraints/indexes/sequences, pgvector values and Alembic revision. The manifest
records SHA-256, source PostgreSQL major, exact extension versions, table row counts
and order-independent content digests. Files are owner-only. Archive failure leaves
a `.partial` directory, which is not a completed backup. No automatic deletions.
Use matching PostgreSQL18 tools; set `PG_BIN` to their bin directory if needed.

```sh
make db-verify BUNDLE=.local/backups/PRINTED_DIRECTORY_NAME
```

This validates file integrity and archive readability. It does not substitute for
a full restore drill. Keep both bundle files together and accept only trusted
backups: PostgreSQL archives execute database SQL when restored.

Transfer the **whole bundle directory** privately (encrypted disk/archive, SFTP or
an approved encrypted backup service). Never put it in Git, a public release or a
public bucket. It includes admin accounts, sessions and visitor/trace records.
Before giving a dataset to someone without permission to see those records,
prepare a separately reviewed sanitized export; the full recovery tool does not
anonymize data. SHA-256 detects corruption, not malicious replacement of both files.

## Destination machine — restore without overwriting existing data

Start the empty destination PostgreSQL as described above. Do **not** run Alembic,
the catalog importer or the web backend first: these create tables and make the
target occupied. Existing users should create a separate empty database rather
than emptying their current one. The tool never drops/cleans a database.

Create a private target env file, for example `.local/restore-target.env`, containing
a full owner `DATABASE_URL` for the intended empty destination. Ensure file mode600
on Unix. This file is explicit and self-contained; a source URL from the terminal
environment cannot override it. The tools prefer `MIGRATION_DATABASE_URL` if set.

```sh
make db-restore BUNDLE=.local/backups/TRANSFERRED_DIRECTORY TARGET_ENV=.local/restore-target.env
```

The tool checks archive hash, same PostgreSQL major, server extension versions and
empty target **before writing**. It restores in one transaction with exit-on-error,
without old machine owners/ACLs. Afterward it verifies every table's row count and
content digest, extension versions and migration revision. A second restore to the
same target is refused. No embeddings are regenerated and no paid API is called.
Keep the application and other database users stopped for the restore/verification.
An advisory lock serializes restores made with this tool; arbitrary SQL clients
must be coordinated separately. Failed post-restore verification leaves the target
for inspection; do not point the app to it until resolved.

Set the application's private `.env` to the verified destination, then:

```sh
make migrate
make doctor-db
make backend
# separate terminal
make frontend
```

Migrations upgrade restored older revisions; run only after verifying the backup
on a compatible code checkout. In production, recreate restricted runtime roles
and grants according to [HTTP security](http-security.md); `--no-owner --no-acl`
makes the restoring identity the owner and deliberately does not copy source roles.
Rotate admin/session secrets and handle copied session records before exposing a
cloned environment. Keep the clone isolated while doing this.

## Assets and model weights

The database stores image URLs, metadata and embeddings, not the model binaries.
Versioned assets (studio/card images) arrive through Git. Private imported source
files and the model artifact do not. For semantic serving, transfer the independently
verified artifact using `make semantic-export` and [setup](setup.md), then point
`EMBEDDING_CACHE_DIR` / `SEMANTIC_MODEL_DIR` at it. Existing vectors remain usable;
query encoders must match their model versions. Do not re-embed just because the
computer changed. Original remote photos require network access or their separately
managed cache. Never copy all of `.local/` or `.env` indiscriminately.

## Routine backups and restore drills

Choose one authoritative host to run backups, using its absolute checkout path and
private owner configuration. Example for cron on a Unix host (adjust paths):

```cron
0 3 * * * cd /path/to/RAD && /path/to/RAD/.venv/bin/python scripts/database.py backup >> /private/path/rad-backup.log 2>&1
```

Create/protect the log destination before scheduling. macOS computers that sleep
should use launchd StartCalendarInterval or a provider backup schedule; cron may miss
sleeping/offline periods. This task does not install a global scheduler. Monitor
exit status, most recent completed backup age, disk space and off-host copy success.
Example policy for this development dataset: daily backups, up to24h RPO, retained
14daily/4weekly/6monthly with encrypted off-host copies. Review recovery time against
a timed restore drill. Define different targets if a day's collection is too valuable
to lose. Retention deletion and off-site upload require explicit operational setup;
no helper silently deletes archives or uploads data.

A second partition/container on the same laptop does not protect against losing
the machine. Keep at least one independently stored encrypted copy. Repeat the
empty-target restore drill after schema/extension upgrades and regularly thereafter.
Record exact source/target versions, elapsed time and verified inventory. Do not
claim recovery based only on the dump command succeeding.

References: [PostgreSQL18 logical backups](https://www.postgresql.org/docs/18/backup-dump.html),
[pg_dump](https://www.postgresql.org/docs/18/app-pgdump.html),
[pg_restore](https://www.postgresql.org/docs/18/app-pgrestore.html),
[Docker Compose volume lifecycle](https://docs.docker.com/reference/cli/docker/compose/down/).
