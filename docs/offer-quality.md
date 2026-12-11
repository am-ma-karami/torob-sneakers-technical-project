# Listing quality and domestic coverage

## Visible evidence, December12

Catalog, featured, finder/search/advisor cards and product headings carry a batched
`quality_summary`. It summarizes **Iranian listings**, not a universal quality of
the canonical shoe. Multiple current seller categories are displayed separately.
Missing/unreviewed/mismatched URL or old evidence remains unknown; conflicting
statements are counted separately. Captures older than7days stay in listing history
but do not supply current card labels. Stock/price freshness is a different clock;
a seller-quality claim does not make an offer buyable.

The product heading shows claims immediately and puts methodology/limitations in
an accessible disclosure. Each listing has separate seller, price and AI sections;
independent authentication is explicitly **unverified**. No authentication workflow,
physical inspection or learned replica-tier classifier is claimed. Country is still
only a source declaration. Lab data describes the original reference model.

`services/quality_summary.py` uses one batched repository query over all listings,
including those beyond the first offers page. It never writes shoe summaries or
changes ranking, vectors or source history. Advisor responses refresh this display
from current evidence without mutating historical recommendation snapshots.

The server always normalizes a price-only AI proposal to `unknown`, including a
schema-valid original/master/copy guess. Price evidence cannot establish these tiers.
Existing optional-click budgets, source/FX prerequisites and fallback remain intact.

Current acceptance cases are frozen in `content/evals/shoe-v6.7.json`: all274 v6.6
cases/splits preserved exactly,20 new free evidence cases and6 new live price-only
abstention cases. Expected outputs are explicitly authored; none is derived by
running the candidate or asking a model to label its own output. These evaluate
claim handling, not the physical authenticity of shoes. Independent human review
of synthetic gold and real authenticity evidence remains pending.

Delivery checks and source-audit limitations: [December12 evidence delivery](quality-evidence-2026-12-12.md).

Current refresh/comparison evidence and operational commands are in the
[2026-12-07 delivery](commerce-data-2026-12-07.md):45 domestic refreshes,9 quarantined
offers, dated3-domain foreign comparisons and bounded local refresh workers.

For the subsequent52-link domestic batch, honest foreign fallback and the newly
authorized evaluation worker, see [2026-12-05 delivery](domestic-expansion-2026-12-05.md).

Quality belongs to an individual store listing, not the canonical shoe, its lab
measurements, brand or seller's country. Implemented in migration011,
`core/offer_quality.py`, `schemas/offer_quality.py`, `repositories/offer_quality.py`,
`services/offer_quality.py` and `components/OfferQuality.tsx`.

Seller declarations are `original`, `master_quality`, `high_copy`, `other`,
`unknown` or `conflicting`. They are marketing claims, never independent
authentication. Country is extracted only from a product-specific origin statement
or an explicit replica country phrase; seller market `IR`, brand nationality and
price are not manufacturing evidence. Supported country aliases are deliberately
limited in the extractor; unrecognized or conflicting countries remain unknown.
Negation, shipping origin, adidas Originals and contradictory statements have
hand-written expected-output tests in `test_offer_quality.py`.

Product identity and quoted source text are reviewed separately from automatic extraction; evidence is append-only in `offer_quality_evidence`.
It stores the exact product text, URL and aware capture time; the latest capture
wins, a newer unknown clears an earlier claim, duplicate input is idempotent and
same-time contradictory input is rejected. A per-listing import lock serializes
concurrent reviews. Old captures remain, and URL changes do not inherit claims.
Capture time means retrieval time, not the seller's last update. A 7-day marker is
a freshness policy, not proof that a declaration remains true. Feed-owned price,
stock, source mapping, observation history and vectors are unchanged by review.

## Review workflow

Use a private ignored directory and a development DB. No import HTTP endpoint:

```sh
PYTHONPATH=backend .venv/bin/python -m app.importers.offer_quality --export .local/offer-quality/baseline
PYTHONPATH=backend .venv/bin/python -m app.importers.offer_quality --audit .local/offer-quality/audit-run --limit 1000
PYTHONPATH=backend .venv/bin/python -m app.importers.offer_quality --input .local/offer-quality/reviewed.jsonl
# Only after examining the dry run:
PYTHONPATH=backend .venv/bin/python -m app.importers.offer_quality --input .local/offer-quality/reviewed.jsonl --apply
```

Export includes `missing-domestic.csv` and an unapproved review queue. The bounded
auditor only requests existing registry-approved domestic URLs: 4 concurrent / 1
per retailer, 12-second socket timeout, 2MB body cap, public DNS check, no redirects,
no retries or environment proxies. Three failures stop remaining requests to that
retailer. Its DNS preflight is defense in depth, not a DNS-pinning guarantee; the
operator-managed allowlist is the authority boundary. Audit directories are private
snapshots; use a new directory per run. It does not execute page scripts or grant
trust to hosts supplied by a feed. It only extracts headings/product-attribute
tables plus the specifically titled product authenticity widget; other custom
widgets and descriptions can require manual inspection. The snapshot parser also
accepts the product-scoped WooCommerce short description, excluding related products.

An audit is a candidate report, **not an approved classification**. Review the
canonical model/generation/edition, exact listing URL and product-specific text;
copy only relevant statements, retain their real capture time and set
`identity_reviewed: true`. Import rows contain exactly `shoe_id`, `offer_key`,
`source_url`, `captured_at`, `product_text`, `identity_reviewed`. Whole-site slogans,
related products, search snippets, prices and store-level legacy originality flags
do not establish a product claim. Unreachable/unreviewed pages remain unknown.

New domestic offers still use the existing exact-reviewed store-link/crawl import.
Never convert ordering from abroad into inventory inside Iran. `domestic_crawls`
retains its default replica rejection. The explicit `--allow-reviewed-replicas`
option accepts a copy-marked listing only with stock `in_stock`, no contradictory
original marker, and review columns `quality_statement_reviewed=yes`,
`quality_evidence_url` equal to the exact product URL and `quality_statement`
explicitly declaring master quality or high copy. It writes independent quality
evidence in the same transaction. Exact identities, prices, qualifiers, approvals
and source guards remain mandatory. No pending dataset batch was mass-approved.
Replica listings visibly warn that lab results describe the original reference.

## Optional price hypothesis

`POST /api/shoes/{slug}/offers/{offer_key}/quality-estimate` resolves the listing
against that shoe in SQL, checks origin and uses the existing quota/concurrency/
token accounting and shared LangChain/Metis adapter. It makes **at most one** paid
call on an explicit click, never on page load. Prompt/schema fingerprints are
recorded by the shared adapter. No seller HTML, user instructions or URLs are
passed as instructions to the model. The model proposes a validated category; price-only proposals are always
normalized to `unknown` by the server; no invented confidence, country,
performance, evidence or authentication certificate is accepted.

The independent statistical comparison runs without a provider call for every
Iranian listing, including declared/conflicting quality. Optional paid inference
remains explicit-click only and is also available alongside a seller declaration;
it cannot overwrite the declaration. No call is made without fresh positive,
in-stock exact-model/variant observations, sourced fresh FX and at least3 distinct
foreign store domains. Multiple retailer IDs on one normalized domain do not increase
source diversity. Explicit manufacturer-SKU/color conflicts are excluded; absent
variant evidence is disclosed as model-level, size/color-unverified comparison.
Median/MAD controls reject excessively dispersed references. Dated accepted source
URLs, original prices and FX evidence are shown in the comparison details.
**Historical MSRP is no longer an inference reference.** Price thresholds are
uncalibrated discrepancy signals, not measured authenticity probabilities. Country
and confidence cannot be inferred. Missing evidence returns insufficient data before
billing; exceptions preserve the listing.

The [2026-12-05 shopping delivery](shopping-readiness-2026-12-05.md) records12
existing price/stock refreshes and13 product-specific seller statements,13127
preserved offer keys, and the partial domestic/foreign evidence coverage. No trained
original/master/high-copy classifier or verified classification accuracy is claimed.

## Local data check, 2026-12-04

Baseline: 871 domestic links, 348/1167 models covered, 819 without a domestic link.
Initial audit: 1 page fetched, 43 failed attempts and 827 skipped after retailer
failures. Counts are not 871 successful checks. One reviewed Adistar3/JI1239 seller
claim was recorded from the downloaded product page.

A later retry fetched806 pages, had9 failed attempts and skipped56 after retailer
failures. Source/canonical identity review was retained only where the newly fetched
heading exactly matched the previously reviewed product title and the exact URL
was unchanged.402 explicit product statements were admitted (396 RedKicks,
5 PLKicks,1 Nikooshoes);247 unchanged-title pages had no recognized declaration and
157 changed/missing headings remain for identity review. These are scoped parser
observations, not a claim that every paragraph on every page was manually audited.
The private retry report/raw captures remain under `.local/offer-quality/`.

Three newly reviewed Katoniify product links for New Balance990v6 (M990GL6,
M990BK6, U990TN6) were admitted after primary product pages confirmed IRT units,
active purchasable in-stock variations and a domestic storefront. Two have explicit
originality/US-production claims; the third stays unknown. No size/color variant
mapping was invented. Private HTML/CSV/review evidence is under
`.local/offer-quality/new-store/`; raw files are not tracked. This small batch
does not complete domestic coverage for the catalog. See MEMORY for latest counts
and verification; runtime stock still expires normally.
Two further reviewed in-stock links for New Balance993/MR993GL and237/MS237BO were
admitted from the same domestic store, with explicit seller-originality statements;
the993 page also explicitly names US production. U993WS was examined but not
imported because this review did not establish its inventory to the same standard.
After both batches:876 domestic links,351/1167 models covered,816 without a domestic
link;406 distinct listings have a sourced seller-originality declaration and one
additional reviewed listing remains unknown. No real price inference was called.
