# Public lightweight demo — December22

This edition was developed on `codex/lightweight-demo`, based on `a0538f1`, and is
now published on the repository’s existing default branch, `feat/volumetric-shoe-intro`.
The normal repository URL and a clone without branch flags select it. Before promotion,
the previous default tip `58376af` was preserved on
`codex/backup-default-before-lightweight-20261222`. The full-photo design branch,
private environment, local PostgreSQL55432 and original assets remain preserved. The root [README](../README.md) is the authoritative
clone-to-run guide. It distinguishes basic no-key browsing from optional Metis and
local E5 query encoding; no automatic paid evaluation or source crawler is enabled.

## Portable data rather than a private database dump

`demo/catalog.json.gz` contains normalized public product facts and pinned E5 text
vectors. All1167 models,27048 measurements,3845 color metadata records and1167 E5
vectors are present;3423 clean-URL historical offer listings are included.9711
query-bearing redirects/tracking URLs are omitted rather than rewritten. Unknown
values, source units, generations/variant identities and observation times remain.
Public measurement/photo-estimate citations are retained as evidence links; their
image files are not included. Text-vector document hashes and actual input hashes
are checked for every product before import.

The exporter uses a repeatable-read/read-only transaction over named public catalog
tables. It never exports account/session/visitor/trace/eval tables, source archives,
raw source captures, seller-evidence history, image/CLIP vectors or model binaries.
It is not a full recovery backup. A complete private restore still requires the
separate [database recovery procedure](database-operations.md).

Gzip JSON preserves nested provenance/nulls and loads with existing Python libraries,
without a Parquet/Pandas dependency or executable SQL restore. Compressed bytes are
hashed in `demo/manifest.json`; decompression is bounded and the importer checks the
format, row identities, measurement values/units, vector dimensions/norms and source
fingerprints. Credential scanning also inspects the decompressed public snapshot.
Imports are atomic, refuse nonempty non-demo databases and retain a matching demo
marker so repeats return `already_loaded` without renewing timestamps or replacing
subsequent local work. New snapshot hashes are refused on an older populated demo;
use a separately prepared fresh demo target, never delete an unrelated database.

## One explicitly illustrative image

The full catalog/studio photographs and GLB assets are omitted from this edition; the full-photo design branch retains them.
`frontend/public/demo/shoe.webp` is the148018-byte shared sample, credited in
[image-attribution.json](../demo/image-attribution.json). The frontend demo flag routes
cards, galleries, featured slides and comparison to it; catalog studio derivatives
and3D activation are bypassed. Color selection and measured anatomy/technical charts
remain; a visible Persian notice identifies the sample and historical prices.

Historical screenshot/video binaries are omitted from this lightweight checkout.
Documentation image links point to their unchanged original immutable Git commit;
old report values are not rewritten as new verification. Brand logos/fonts and small
vector UI/technical diagrams are separate from product photography. Shallow single-
branch cloning is necessary to avoid downloading heavy older Git history.

## Isolated startup

The stdlib-only configure helper creates private random settings without overwriting
an existing `.env` or printing credentials. Native startup uses its own cluster in
`.local/demo-postgres`, port55433/database `rad_demo`, and refuses conflicting ports,
partial clusters or a mismatched PostgreSQL major. Docker has a distinct Compose
project/volume, an explicit database-health → migration/seed → API-ready → frontend
chain and only a loopback web port. Both API Dockerfiles set the source import path explicitly so repository-root
data and SPA paths do not drift to site-packages after a wheel install. Basic
containers use the core lockfile and no
private archive/model mounts. Both paths preserve data over normal stop/start.

The production/private Compose remains distinct and requires its original roles,
secrets and full semantic assets; it is not the public-demo quick start.

## Fresh verification and limits

After promotion, a second anonymous shallow clone used the ordinary repository URL
without any branch flag. It selected default branch `feat/volumetric-shoe-intro` at
`6fa3f50`, with the1167-model snapshot and one sample photograph intact. The GitHub
README contents endpoint without a ref also matched that checkout. This verifies
that the repository root and ordinary clone expose the documented edition. No runtime
code or data changed during promotion, so the startup/test results below are retained
from their recorded source versions rather than claimed as rerun.

A fresh anonymous HTTPS shallow clone of public commit `ee22583` was replayed on
this macOS host. It contained one Git history commit:8,748,526 Git-object bytes
(8.34MiB) and19,269,294 checked-out source bytes (18.38MiB), before dependencies.
Fresh Python/core and Node installs, generated local credentials, a brand-new
PostgreSQL18 cluster, migrations013, snapshot validation/import, idempotent repeat,
database diagnostics, production build and actual API/frontend/sample-photo HTTP
checks all passed. No private source inputs, model packages/weights or paid calls
were required. The documented alternate ports8002/5175 were used because the original
site already owned8000/5173. The first busy-port attempt remains recorded as a failed
server stage, not a pass. Disposable clone processes/database/files were removed;
the task's persistent demo database was resumed, and the original site was untouched.

- Fresh Python3.11 virtual environment: core lockfile installation, editable package,
  native PostgreSQL18/pgvector initialization, migrations through013 and complete
  public snapshot import succeeded. Repeated seed reported `already_loaded`.
- Full backend/tool suite:928 passed,4 skipped in101.90s. The skips are four Pillow-
  dependent image-worker tests, deliberately outside the core-only install. An initial
  three-failure run exposed headerless fake requests that depended on an empty proxy
  secret; the test doubles now include headers, without changing security behavior.
- Frontend unit:79 passed after preserving the sample’s verified CSS orientation. Production build/typecheck and lint passed; the final main JavaScript chunk is below500kB. No heavy shoe assets are in the build.
- All208 free evaluation contracts passed, gate100, zero provider calls. No gold/split
  was weakened; the earlier full corrected live-model gate remains open.
- Real Chromium demo journeys:15/15 across desktop/tablet/mobile, with zero paid
  calls: labeled single-image home, real catalog/brand navigation, exact color choice,
  anatomy, real-weight comparison and no-key typed finder. Initial test failures were
  corrected for the actual comparison heading, offscreen lazy loading and transitional
  hero nodes. This is the explicit demo profile, not the original full-photo browser suite.
- Actual E5 validation reused the existing pinned local weights read-only:1167/1167
  current source/input fingerprints match,3 recomputed vectors have cosine agreement
  above0.9999998,3 real queries retrieve scores over178 SQL-eligible light running
  products. No vector writes or model download occurred. This proves functional
  compatibility, not independently labeled buyer relevance or optional download reachability.

All1167 catalog cards and detail outputs plus3423 offer outputs passed service/Pydantic
serialization validation in8.13s; this is not described as HTTP route coverage.

The private verification receipts remain under `.local/demo-verification`. The full
private original catalog was read only during export; all setup/testing writes used
the separate demo cluster or disposable test schemas. Source checks cover Ruff,
mypy140 modules, architecture, eval metadata, credential scanning and whitespace.

Docker/Compose structure and isolation were checked, but Docker is not installed on
this host: no actual container, Linux build, hosted TLS, remote CI or public deployment
success is claimed. Native macOS/core startup and the browser paths above were actually
executed. Optional fresh weight downloads and live Metis calls were not performed.
