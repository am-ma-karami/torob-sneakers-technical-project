# Backend, browser and agent boundary review — 2026-12-05

Latest follow-up: [December8 backend review](backend-security-2026-12-08.md) adds
strict configuration/replication/header/body guards, bounded source decoding,
authentication retention and patched optional model/image dependencies. The results
below remain the historical December5 evidence, not the current test counts.

This supplements the historical [agent review](agentic-security.md). The scope is
this checkout and isolated loopback tests, not a penetration test of a public server.
Security is not complete or certified. No deployment, data migration, vector refresh,
paid model call, commit or push was performed for this review.

## Reproduced defects and fixes

| Finding | Implemented control | Evidence |
| --- | --- | --- |
| A supplied Host could authorize its own Origin; advisor duplicated this check. | `core/admin_auth.validate_origin` accepts only configured `CORS_ORIGINS`, never request-derived origins. Both advisor session creation and turns use it. `core/security.HTTPBoundaryMiddleware` admits exact configured hostnames plus loopback health/test hosts. | Forged Host/Origin rejected before search; unknown/suffix hosts blocked; legitimate origins and loopback IPv4/IPv6 remain supported. |
| Early size/rate errors and unexpected errors lacked the full response policy. | Outer ASGI boundary applies no-store, nosniff, DENY, permissions/referrer policy and restrictive JSON API CSP; generic 500 handler includes these too. Redirects retain their stricter no-referrer. | Success, 404, oversized body and synthetic private-context 500 tests; existing commerce redirect regression. |
| Nginx child locations with add_header silently replaced parent security headers. | Shared `frontend/security-headers.conf` is included at server, cached assets and rate-error locations; Docker copies it to the included path. Added object-src and frame protections. Development Vite also supplies basic browser headers. | Static configuration regression plus development-browser header checks; actual Nginx startup NOT verified. |
| Request buffering had no total time/event bound, and duplicate Content-Length was collapsed. | `BodyLimitMiddleware`: 16KiB, 10s total body-read deadline, 1024 ASGI events; ambiguous CL/TE rejected. Edge body/header deadlines are 10s too. | Synthetic chunked, empty-event, slow-stream, ordinary and oversized body tests. HTTP wire parsing also depends on the deployed server/proxy. |
| Proxy mode could skip local quotas even when reached directly. | Protected API paths require constant-time verified `X-Rad-Proxy-Key`; only health/ready bypass the key. Shared `client_address` ignores arbitrary forwarded IPs and accepts only parsed IPs from the authenticated edge. Admin peer throttles now use this helper too. | Direct/forged requests fail; valid proxy requests succeed; ordinary in-process quotas remain tested. |
| Production accepted non-HTTPS/ambiguous origins and a powerful runtime DB user. | Startup rejects missing secure cookies/hash secret, invalid/non-HTTPS origins, missing proxy secret in proxy mode, elevated database roles, database/schema CREATE, and membership of elevated/object-owner roles. Schema/OpenAPI docs are development-only. | Configuration tests; role SQL rejects the isolated schema owner and accepts restricted pg_read_all_data inside a rolled-back/local-role test transaction. |
| cross-spawn7.0.6 had known Windows command/argument injection advisories. | Scoped lockfile update to7.1.2; no blanket dependency upgrade. This is a transitive development dependency via ESLint, not evidence of exploitation of the Linux web runtime. | Fresh npm audit returns0 advisories; lint/build/tests pass. |

The original HTTP reproductions had16 failures/1 pass (one DB test excluded).
The dedicated HTTP/configuration file now contains32 tests. It includes positive
controls, so blanket rejection is not counted as successful security behavior.
Existing27 agent regressions still cover credentials, malicious/ordinary product
prose, explanation ownership, terminal states and stale execution leases.

## Agent security retained

The model has no SQL, shell, arbitrary network, purchase, import or admin execution
tool. LangGraph paths remain bounded. Cookie ownership, operation versions/digests,
idempotency and leases are enforced outside the model. SQL eligibility/Python ranking
and exact evidence IDs/values/units/hashes remain authoritative. Generation failures
retain valid search results. The only provider client remains `services/llm.py`;
its input/credential guards, budgets, call/concurrency limits and disabled retries/
tracing are retained. The canonical image downloader is allowlisted and bounded.
React text rendering is retained; no raw model HTML execution was added.

Known limitations remain: regex filtering is not comprehensive DLP, live prompt
attack resistance is not proven by deterministic fixtures, and future privileged
tools require independent actor/resource/argument authorization. Previously approved
paid runs are not new security verification for this source version.

## Production setup is deliberately fail-closed

Local development still uses `make backend` / `make frontend`, loopback HTTP and
the existing private `.env`. `make backend` now disables Uvicorn proxy-header trust;
only the authenticated application helper may use forwarded identity. Never expose
Vite or the development backend directly to the Internet.

For deployment, configure explicitly:

1. `ENVIRONMENT=production`, `ADMIN_COOKIE_SECURE=true`, and JSON `CORS_ORIGINS`
   containing exact public HTTPS origins, e.g. `["https://shoes.example.com"]`.
   No wildcard, path, embedded credentials, query or HTTP origin is accepted.
   These configured hostnames also define the API Host allowlist. Loopback health
   probes remain allowed; health/readiness reveal no credentials or user data.
2. Private distinct `AI_HASH_SECRET` (at least32 characters) and `AI_PROXY_SECRET`
   (32–128 URL-safe characters), and bounded provider/evaluation quotas. Keep secrets
   in private deployment configuration; never put the proxy key in browser code.
3. Use a separate DML-only API database identity. **Read-only local inspection found
   the current development connection is a superuser**; its privileges and data were
   not changed. That identity now fails production startup. Provision a separate
   role through the database administrator before deploying. It must not own the
   database/schema/tables, be a member of their owner, or have elevated role flags.
4. Compose now requires `RUNTIME_DATABASE_URL` for that identity. Its migration
   owner connection is passed separately as `MIGRATION_DATABASE_URL`; the container
   uses it only for Alembic and unsets it before Uvicorn. Local tooling continues to
   use its existing `DATABASE_URL`; nothing rewrites the developer's credentials.
   Direct container execution can provide both URLs. In production, using one
   owner URL for both will fail the runtime guard. Container backend/frontend drop
   Linux capabilities and disable privilege escalation; runtime image checks remain
   pending because Docker/Nginx are unavailable on this host.

Example **operator provisioning**, not automatically executed by this task, for the
existing `rad` database and migration owner `rad` (adapt names/schema before use):

```sql
CREATE ROLE rad_api LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
-- In psql: use \password rad_api interactively; never paste a password into Git.
REVOKE CREATE ON DATABASE rad FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE rad TO rad_api;
GRANT USAGE ON SCHEMA public TO rad_api;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO rad_api;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO rad_api;
ALTER DEFAULT PRIVILEGES FOR ROLE rad IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO rad_api;
ALTER DEFAULT PRIVILEGES FOR ROLE rad IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO rad_api;
```

An administrator should run this only on the intended deployment database, after
reviewing existing clients and grants. Install pgvector/pg_trgm and perform migrations
with the migration identity, not the runtime user. Provision required privileges
for future migration owners explicitly. The guard checks dangerous grants; it does
not promise all required DML grants exist, so verify readiness and real workflows.

Terminate TLS at the trusted public edge, with a real certificate, HTTPS redirect
and HSTS after HTTPS is proven. Keep backend/database ports private; Compose exposes
only frontend on loopback8080. If another reverse proxy precedes Nginx, configure
real-IP trust only for that proxy's exact network/address, sanitize incoming forwarded
headers, and test that different visitors receive distinct quotas. Do not trust all
Internet forwarding headers or enable Uvicorn's generic proxy-header processing.

## Fresh verification and remaining deployment work

- Backend:617/617 tests pass (57.30s), including new32 HTTP/config tests and existing
  agent/auth/commerce/evaluation regressions. Temporary `rad_test_*` schemas only.
- Frontend:42/42 unit tests pass;4/4 Chromium browser checks pass on desktop/mobile
  (3.2s): protected admin/API, cross-origin AI/session rejection, ordinary brand
  navigation and HTML-looking query rendering without script execution. Browser
  infrastructure was isolated on8001/5174 with model key empty and worker disabled.
- Free regression evaluation:116/116 pass, gate pass,0 provider calls/cost. This is
  contract correctness, not live model accuracy or a penetration-test success rate.
- Architecture/secrets/Ruff/mypy(111 files)/ESLint/TypeScript/build/diff checks pass;
  existing large3D-chunk build warning remains.
- npm registry audit:0 known advisories after the scoped patch. OSV batch query of
  all71 pinned Python packages returned71 results, no per-result errors and no known
  advisories. Native images, optional embedding lock, browser/system software and
  unpublished vulnerabilities are outside those specific dependency checks.

Reproduce ordinary checks with `make check`, `make eval-offline`, and browser checks
against isolated loopback servers using `http-security.spec.ts`. Use `npm audit`
for a fresh network dependency check. Paid/live evaluations are opt-in only.

Still required on the real deployment: provision/verify the restricted runtime role,
build/start the actual container images and run `nginx -t`, verify headers on HTML,
assets, 429/413/500 and redirects, TLS/cookies/real client IP/firewall configuration,
private backup restoration, capacity/abuse testing and billing ceilings. No public
server, wallet, backup or firewall verification is claimed here.

References: [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html),
[Nginx add_header inheritance](https://nginx.org/en/docs/http/ngx_http_headers_module.html),
[OWASP agent controls](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html),
[cross-spawn advisory and patched versions](https://github.com/advisories/GHSA-w3gc-668g-rf8f).
These are control references, not endorsements or certification of this project.
