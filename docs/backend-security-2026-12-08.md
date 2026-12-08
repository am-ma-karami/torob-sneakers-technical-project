# Backend security review — December 8, 2026

This review covers the repository's 37 API paths / 39 GET/POST operations,
administration and anonymous session boundaries, SQL/repository access, AI admission,
source downloads, import/embedding entry points and deployment configuration.
It combines source review, isolated adversarial tests, browser checks, dependency
advisories and read-only checks of the local database. It is not a public-server
penetration test or a claim that every possible vulnerability has been eliminated.

## Changes and reproductions

| Area | Finding and change | Implementation / evidence |
| --- | --- | --- |
| Production configuration | An unrecognized environment such as `Production` silently skipped production guards. Only `development` and `production` are now valid. HTTP rate limits must be positive/bounded; production rejects reusing the hash secret as the proxy secret. | `core/config.py`; configuration regressions. This is misconfiguration hardening, not a demonstrated remote privilege escalation. |
| Runtime DB privileges | The DML-only startup check missed the role's `REPLICATION` flag and membership of such roles. Both now prevent production startup. Existing owner/superuser/CREATE checks remain. | `repositories/runtime_security.py`; two real temporary-role tests, rolled back completely. No deployed role/grant was modified. |
| HTTP authority and framing | Duplicate security-relevant headers could be interpreted differently across layers. Reject duplicate Host/Origin/Cookie/CSRF/proxy/Content-Type/framing headers; allow genuinely repeatable headers. Cap header count at128 and aggregate name/value bytes at32768. | `core/security.py`; rejection occurs before application work and retains response security headers. |
| Request bodies | Python integer parsing accepted non-HTTP length syntax. Require ASCII decimal Content-Length, reject actual/declared length mismatch and stop on client disconnect. Existing16KiB/10s/1024-event limits remain. | ASGI framing regressions and ordinary-body positive controls. Actual wire parsing also depends on Uvicorn/proxy; no deployed request-smuggling exploit is claimed. |
| Untrusted source responses | FX read the complete response before checking size. A shared bounded reader now limits both wire bytes and decompressed output, validates declared size, incrementally decodes gzip/deflate and rejects unsupported/truncated encodings. | `core/outbound.py`, `services/exchange_rates.py`, `importers/quality_pages.py`, `embeddings/images.py`; oversized/chunked/compressed-bomb/slow-stream regressions. |
| Network resource bounds | FX has a20s total async deadline. HTML/image reads check a30s/45s budget between raw network reads, with12s/15s socket timeouts. Avoid minimum-size chunk buffering, which could hide a slow-drip stream from deadline checks. Source HTTP clients ignore environment proxies. | Synthetic clock and async cancellation tests. Sync budgets are cooperative and may overrun by a blocked socket read; DNS/OS scheduling are not hard real-time guarantees. Failed fetches preserve prior valid observations/quotes. |
| Image identity/decoders | A raw primary-photo prefix admitted literal/encoded path traversal that URL normalization could move outside the selected product. Validate decoded segments before fetch/cache use; allow only JPEG/PNG/WebP decoders for canonical photos. | `embeddings/images.py`, `embeddings/clip.py`; five traversal cases and three rejected legacy image formats. Existing1167 cached photos have JPEG/WebP signatures. |
| Authentication retention | Expired admin sessions and obsolete login-throttle windows were not in scheduled cleanup. Add both to the existing bounded, advisory-locked, skip-locked maintenance job. Active sessions and active failure counters remain. | `services/ai_maintenance.py`; isolated retention regression with batch1. No manual cleanup of real records was performed as test setup. |
| Dependencies | Fresh OSV queries confirmed affected Pillow12.3.0 and Transformers4.57.6. Pin Pillow13.0.0, Transformers5.10.4 and their compatible Hub/CLI dependencies. Reject the yanked5.10.0 candidate. | `requirements-embeddings.lock`, `pyproject.toml`; PyPI metadata, `pip check`, final OSV query of91 packages: no returned advisories or per-result errors. This is a dated known-advisory result, not a universal safety guarantee. |
| CLIP upgrade compatibility | Transformers5 changed tokenizer helpers and feature return values. Preserve BOS/chunk/EOS and projected feature normalization through a small adapter update; retain model revisions, pooling recipes, IDs and stored vectors. | `embeddings/clip.py`, `embeddings/text.py`; actual cached encoder/pgvector verification described below. No re-embedding or vector replacement. |

The initial32 new adversarial variants all failed on the previous implementation.
Additional positive/negative cases cover the new reader, all17 protected admin
operations, restricted decoders and the small-chunk deadline. During the upgrade,
an absent tokenizer helper and changed type declarations were reproduced and fixed;
no guard or expected outcome was weakened to pass tests.

## Boundaries reviewed and retained

- Every protected admin operation rejects anonymous access; existing authentication,
  disabled/expired-user, logout/revocation, CSRF, configured Origin and brute-force
  controls remain covered. Public admin registration does not exist.
- Advisor/explanation IDs remain bound to server-owned cookie hashes, versions,
  request digests, leases and terminal job states. A different owner cannot run or
  read another job; uncertain paid attempts do not automatically rebill.
- SQL values are bound through SQLAlchemy; sort/filter identifiers come from
  validated allowlists. No user/model SQL, shell or arbitrary file/network tool was
  added. CLI input files and local model caches remain operator-controlled.
- Catalog/store URLs remain behind the exact operator-managed HTTPS host registry;
  purchase redirects are revalidated. Canonical photos retain their exact host and
  product path. Retailer crawling rejects non-public DNS answers and redirects.
  DNS check/connection rebinding is not eliminated by that preflight: independent
  deployment egress restrictions remain necessary. No arbitrary-URL fetch API exists.
- Provider clients remain exclusively in `services/llm.py`; per-peer/global quotas,
  operation/concurrency budgets, prompt/output limits and privacy-safe telemetry are
  retained. There were zero paid inference calls in this review.
- No schema migration, catalog import, price/quality rewrite, production grant change,
  historical eval deletion, embedding write or frontend design change was made.

## Verification

Final `make check` passed:755 backend tests (76.22s),48 frontend tests, architecture,
credential scan, Ruff, mypy(124 files), ESLint, TypeScript and production build. All47
new security regressions passed separately in1.13s. Isolated browser security checks
passed6/6 in5.9s on desktop/tablet/mobile. `pip check` and read-only `doctor-db` passed
(migration011,pgvector0.8.7,1167 products). Eight actual HTTP boundary/health checks
passed after restarting the main local API with its existing worker/FX configuration.
Test-only8001/5174 processes and their exact random schema were cleaned up; temporary
replication-role changes were rolled back. Main data/services were retained.

Follow-up validation of committed `eccb401` passed without further application changes:

| Check | Fresh result |
| --- | --- |
| Complete `make check` |755 backend tests/90.36s,48 frontend tests; architecture/secrets/lint/types/build passed |
| Entire non-live Playwright suite |141/141 in3.9min, desktop/tablet/mobile; real local APIs plus explicit AI/UI fixtures; `@live` excluded |
| Regression contract evaluation |162/162, gate pass; zero provider calls/cost; p50/p95=12.46/543.43ms |
| Actual cached encoders / stored retrieval / SQL-grounded RAG |1167 products,3501 vectors,9 recomputed-vector comparisons,4 retrieval queries,6 grounded claims; pass/16.79s; zero vector writes |
| Database/dependencies/main API |doctor-db/pip check passed; migration011 and health/ready1167 |

The follow-up used a separately cloned schema and synthetic administrator; its servers,
schema and private credentials were removed afterwards. Original evaluation history,
prices and vectors were retained. No paid/live Metis evaluation, external store refresh,
production deployment or new application change was needed. Private receipts are in
`.local/retest-2026-12-08/`. Contract success is not a live-model accuracy score.

The final dependency-upgrade check initially stopped at type declarations, which were
fixed before these final results. The minimum-chunk deadline regression also reproduced
a buffering mistake during implementation; it was corrected before the final755 run.
See [MEMORY](../MEMORY.md) for the current checkpoint. Private receipts remain under
`.local/security-review-2026-12-08/` and are intentionally excluded from Git.

Actual upgraded encoders verified1167 products,2334 CLIP512D vectors,1167 E5384D
vectors and1167 cached photos. Nine recomputed sample vectors had cosine similarity
greater than0.999 to the stored values (minimum approximately0.99999985); four actual
retrieval queries and six deterministic SQL-grounded RAG claims passed. This proves
the tested compatibility, not human relevance quality or current remote photo content.
The read transaction was explicitly read-only; provider calls and vector writes:0.

The optional `CLIPImageProcessor` warns that it uses the PIL fallback without
torchvision; this is the tested CPU path. The existing approximately626k Three.js
build warning remains unrelated to backend security.

## Deployment work still requiring actual infrastructure

The local development connection remains a superuser and is not suitable for public
runtime use. Production startup rejects it; provision and verify the separate DML-only
role described in [HTTP deployment guidance](http-security.md). Do not expose local
Vite/development API ports. Docker/Nginx are unavailable on this host, so container
startup, `nginx -t`, TLS, trusted proxy/client-IP configuration, firewall/egress policy,
real backup restore, public abuse/load tests and secret provisioning are not certified
by this review. A sufficiently large distributed attack still needs edge capacity
controls; the in-memory development limiter is not a global distributed limiter.

The implementation was initially commit-only. The user subsequently authorized GitHub
publication of the completed audit/fix and validation commits. Deployment remains
outside this authorization; historical design/backup branches stay unchanged.

## Sources checked

- [OWASP REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
  and [authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html).
- [Pillow affected range and13.0.0 fix](https://github.com/advisories/GHSA-22hg-r758-rrw9).
- [Transformers configuration RCE advisory](https://github.com/advisories/GHSA-29pf-2h5f-8g72)
  and [path-write advisory](https://github.com/advisories/GHSA-xrqw-3rrv-vx5w).
- [OSV query API](https://api.osv.dev/v1/querybatch) and PyPI release metadata were
  queried directly for the locked versions. Not every advisory path is reachable
  through RAD's pinned local model loaders; no prior exploitation is alleged.
