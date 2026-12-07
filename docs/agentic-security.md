# Agentic security review — 2026-12-02

This is the historical agent-boundary report. The subsequent
[2026-12-05 backend/browser review](http-security.md) records new Host/Origin,
proxy, body/header, database-permission and dependency fixes with fresh tests.

Scope: the existing bounded LangGraph advisor, shared LangChain/Metis boundary,
retrieved product evidence, anonymous session ownership, deferred AI explanations,
and the existing admission/authorization controls. Source and isolated local tests
were reviewed; no live provider call, public penetration test or dependency-CVE scan
was performed. This is not a security certification or proof against all injections.

## Trust boundaries already in place

- The model proposes typed intent/routes/claims. It cannot execute SQL, shell,
  arbitrary HTTP tools, imports, purchases or administrative actions. Graph routes
  are bounded; search requires server-owned review/confirmation. Product IDs come
  from server-owned result lists; SQL eligibility and Python ranking remain authoritative.
- `services/advisor.py` and `repositories/advisor.py` enforce cookie ownership,
  version/request digest, idempotency, short claims and final turn leases. Extra
  browser-provided intent/fact fields are rejected by the request schema.
- `services/rag_generation.py` validates exact evidence IDs, values, units, wording,
  mandatory limitations, ranked order and fresh source hashes. Generation failure
  retains valid cards; raw HTML is not executed by the React chat renderer.
- Origin checks protect mutation endpoints. Explanation IDs alone do not authorize
  access: the cookie owner and job kind must also match. Cookies are HttpOnly and
  SameSite strict; production runtime requires secure cookies and explicit origins.
- `services/ai_runtime.py` maintains atomic peer/global PostgreSQL call budgets,
  per-operation call caps, bounded provider slots and privacy-safe metrics. Forwarded
  peer addresses require the configured proxy secret. Provider retries/tracing are
  disabled, and prompts are bounded. Image fetching uses a canonical HTTPS host/path
  allowlist, validates redirects and limits downloaded bytes/dimensions; the LLM
  cannot supply an arbitrary URL to that downloader.

## Reproduced gaps and changes

| Gap | Change | Local evidence |
| --- | --- | --- |
| An explanation could publish after its execution lease or job expiry; publication did not require a freshly loaded running state. | `services/ai_jobs.py::explain` refreshes locked rows and checks owner/kind/status/lease/expiry again immediately before publication. Publication/failure locks have a 2s transaction-local timeout. | Independent DB sessions expire, cancel or replace the operation while generation is running; stale output is rejected. |
| Non-pending job states could fall through to generation. Unhandled failures were left running. | Only pending jobs start work; failed/cancelled/unknown states return unavailable. A failed attempt is marked failed only if the owner and lease still match. Polling does not retry uncertain paid work. | Terminal-state, exception and repeated-poll tests, plus existing owned/cache/concurrent tests. |
| Catalog prose filtering missed some Persian, multiline and full-width instruction variants. | `rag_context.safe_text` scans normalized NFKC/control-stripped text, checks recognized credential patterns, and excludes high-confidence Persian/English instruction or medical-promise phrases. | Paired malicious and ordinary-prose controls. This remains defense in depth; exact claim validation and restricted capabilities are the enforcement boundary. |
| Credential-looking input could reach the provider adapter. | `core/ai_security.py` rejects recognized Metis/OpenAI/GitHub/AWS/bearer/private-key patterns. Advisor/search entry points reject such input with a generic 422 before interpretation/storage. `llm.structured` independently checks the complete serialized input/instructions and configured provider/hash/proxy secrets before paid admission or client construction. | Synthetic credentials never reach the provider constructor, paid admission, retrieval or advisor state. Errors never echo the submitted value. |

No prompts, provider options, ranking, dataset gold, migrations, vectors or dependencies
were changed. Previously saved messages and evaluation records were not rewritten.

## Verification and repeatable checks

The first new adversarial reproduction had **18 failures / 1 pass** before changes.
The final dedicated `backend/tests/test_agent_security.py` includes **27** cases;
existing ownership, CSRF, evidence-forgery, quota, replay and privacy regressions
also remain in the normal test suite.

Historical checks on the2026-12-02 working tree:

- `make test`: **432 backend tests passed** (50.16s), **38 frontend tests passed**.
- Focused security/advisor/RAG/delivery/harness checks: **110 passed** (17.77s).
- `make eval-offline`: **116/116** contract cases, score100, gate pass; **0 provider
  calls, 0 tokens, $0 provider cost**. This measures deterministic contracts, not
  actual-model attack resistance or live recommendation accuracy.
- Ruff, `mypy backend/app` (97 files), architecture and credential scans, diff checks
  and `make doctor` passed. The credential scanner initially flagged a literal
  private-key marker in a synthetic test; that fixture now constructs the marker
  without weakening the scanner. No real key was used in the test.

Run the dedicated checks with:

```sh
.venv/bin/pytest -q backend/tests/test_agent_security.py
make architecture secrets
make test
make eval-offline
```

These tests run in ordinary CI via pytest; real model clients are blocked in test
fixtures. A future live adversarial evaluation needs a separately approved call cap.
The implementation review did not itself authorize publication. The user later
explicitly authorized the2026-12-02 batch push; its verified Git checkpoint is in
MEMORY.md. No deployment was performed.

## Limits and follow-up

Credential pattern recognition is not comprehensive DLP: arbitrary unprefixed
secrets, personal information, encoded/split credentials and all languages are not
guaranteed to be detected. Catalog text filtering cannot prove that text is benign;
never replace authorization or source validation with regexes or a model decision.
The current model has no privileged execution tools; future tools need their own
actor/resource/argument checks outside the prompt and must not inherit blanket access.

Production HTTPS/proxy configuration, distributed deployment, dependency advisories,
backup restoration and public abuse/load behavior were not verified here. Retain the
existing production-readiness checks and configure credentials through private
deployment settings. Do not copy real visitor inputs or credentials into tests/docs.

Review reference: [OWASP AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html),
particularly least privilege, external authorization, isolated memory, output
validation, data protection and adversarial tests. The findings and measured results
above come from this repository's code and local tests, not from an OWASP endorsement.
