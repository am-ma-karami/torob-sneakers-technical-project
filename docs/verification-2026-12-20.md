# Metis evaluation and real advisor verification — December 20

This verification separates the full pre-fix model run from focused post-fix checks.
Current full-suite live approval is pending; a focused pass is not a full release pass.
Source starts at e69988d with the price-validation correction uncommitted. No gold,
split, prompt, catalog data, embedding, migration or dependency changed.

## Finding and correction

The full v6.10 live run completed all112 cases:110 passed,114 provider calls, gate
FAIL despite the99.6 score. Both failures were in unsupported monetary bounds:
`intent_unsupported_budget_toman` and `v6_unsupported_2`. The provider retained a
numeric price ceiling in semantic text but omitted its unsupported limitation.
The current advisor has no hard numeric price eligibility filter; this must not
appear satisfied merely because the model mentioned it.

A literal-preservation guard in `services/intent_evidence.py`, invoked by
`services/search_intent.py`, now retains supported-syntax explicit monetary bounds
as unsupported requirements when omitted. It does not invent a numeric budget,
apply a price filter, or promote affordability to a mandatory ceiling. Existing
monetary limitations remain intact; soft/withdrawn wishes stay separate. Currency
anchors permit the price-specific clarification for source currency-only clauses.
Twelve regression/negative-control cases were added. Six assertions failed before
implementation; all12 now pass. Original expected eval outputs remain unchanged.

## Fresh results

| Check | Result and scope |
| --- | --- |
| Full free contracts before correction | 208/208, zero provider calls |
| Full live before correction | 110/112,114 calls, gate FAIL; retained |
| Full free contracts after correction | 208/208, zero provider calls |
| Focused live after correction | Two failed cases × three repetitions:6/6 trials pass,6 calls; not a whole-suite score |
| Backend/tool tests | 916/916 in84.22s; disposable database removed afterward |
| Frontend unit tests | 74/74 in4.10s; no frontend implementation changed |
| Verifier negative controls | 9/9; duplicate/invalid trials, bad rubric checks and previous gold preservation |
| Static checks | Ruff, mypy139 files, architecture, eval-reference, credential scan and whitespace passed |
| Real advisor HTTP | 16/16 checks passed,4 provider calls across initial request, refinement and factual comparison |

The first backend test harness attempt set only TEST_DATABASE_URL. Two direct-driver
checks deliberately using DATABASE_URL reached a different database/schema and failed
(914 passed/2 failed). Repeating with both variables pointing at the same new disposable
database passed all916. Both receipts remain private; neither attempt modified the
original catalog. Earlier browser195/195 checks remain December17 evidence, not rerun here.

## Real conversation scope

Production advisor/session/explanation routes were served on a temporary loopback
instance of the same corrected application. A private operator wrapper imposed a
persistent four-admission guard without mocking provider/search/output, disabled its
eval/FX workers and tagged synthetic traces as evaluation traffic. DNT requests kept
synthetic product outcomes out of user KPIs. The temporary server was stopped afterward.
The normal8000/5173 site remains running.

- Walking, preferred Nike, affordability and durability: HTTP200,9 cards and an actual
  model explanation; the preferred brand was not made mandatory.
- Softer-foam refinement: HTTP200,9 cards and an actual model explanation; walking,
  durability, soft brand and affordability remained intact.
- Comparing the first two weights: HTTP200; deterministic numeric facts matched SQL.
- Session reload retained the revision; clarification stayed within three questions;
  all four provider calls were accounted for, with no operator-budget rejection.

The full/focused runs are retained in the protected admin evaluation history:
`070b3d70-466c-4edf-a4ec-7f636265384e` and
`166daca5-b05f-4c6d-aa38-ae607e801938`.
Private raw receipts/helpers are under `.local/full-verification-20261220/`.
No credentials, visitor identities or raw dataset should be published.

## Budget and remaining gate

Authorized125 calls; used124 =114 full +6 focused +4 real chat. One remains.
An increase of120 (total245) was requested for a new complete112-case run with
up to121 admissions on the corrected fingerprint. It has not been run or counted as
passed pending explicit approval. Human relevance/buyer review, calibrated price-quality
inference and actual public deployment remain separate open requirements.
