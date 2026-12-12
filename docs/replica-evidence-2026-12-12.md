# Reviewed replica evidence and price hypotheses — 2026-12-12

## Seller declarations actually recorded

Five append-only quality observations were admitted after an inspected rollback dry
run: four new, explicitly master-declared Iranian listings and one high-copy claim
on an existing listing. History1375→1380, offers13130→13134, source mappings6635→6639.
All13130 pre-existing offer payload fingerprints and every prior source mapping
were checked unchanged; canonical shoes1167, metrics27048, variants3845 and vectors
3501 were retained. No canonical color mapping or size inventory was invented.

| Canonical model | Reviewed seller statement | Source |
| --- | --- | --- |
| Nike V2K Run | مستر ویتنامی, blue/white listing | [Pelaza](https://www.pelaza.com/product/nike-v2k-run-lite-baby-blue-white/) |
| Nike V2K Run | مستر کوالیتی, Vietnam; brown listing | [Pelaza](https://www.pelaza.com/product/nike-v2k-run-brown/) |
| Air Jordan 1 Low | مستر کوالیتی, Vietnam; Homage color/edition retained | [Pelaza](https://www.pelaza.com/product/air-jordan-1-low-homage/) |
| Air Jordan 1 Low | مستر کوالیتی, Vietnam; Year Of The Dragon color/edition retained | [Pelaza](https://www.pelaza.com/product/air-jordan-1-low-year-of-the-dragon/) |
| ASICS Gel Nimbus25 | هایکپی درجه یک ویتنامی; existing women's listing | [Noorafit](https://noorafit.com/product/%da%a9%d8%aa%d9%88%d9%86%db%8c-%d8%a7%d8%b3%db%8c%da%a9%d8%b3-%da%98%d9%84-%d9%86%db%8c%d9%85%d8%a8%d8%a7%d8%b3-25-%d8%b2%d9%86%d8%a7%d9%86%d9%87/) |

These are seller marketing claims and claimed origin, not physical authentication,
replica lab measurements or verified manufacturing location. Existing seller-original
claims on V2K remain alongside master listings; a model can have multiple listing types.
The current summaries show2 master listings per master model and1 high-copy listing
for Nimbus25. The canonical reference measurements still describe the reference model.

Four new listings passed the existing `reviewed_offer(...allow_reviewed_replicas=True)`
path with fixed manually reviewed model IDs, explicit declarations, approved domains,
positive matching IRR/IRT prices and actual active/purchasable variations. Scoped
JSON-LD UnitPriceSpecification IRR amounts matched visible variation prices in toman.
No range/unknown stock/unspecified generation was accepted. Source prices at capture:
V2K12,095,000/12,295,000 toman; Jordan10,995,000/11,245,000 toman. Capture times, exact
quotes, raw HTML/hashes, reviewed manifests, dry-run and applied receipts stay private.

## Scope and parser correction

All878 previously captured domestic pages were rescanned locally with expanded scoped
product-description reading, finding the missed Noorafit declaration.32 primary pages
were freshly fetched (29Pelaza catalog candidates,1existing Noorafit,2Jordan links):
all32 succeeded.15 explicit master candidates and1 high-copy candidate were reviewed;
4master+1high-copy admitted. Two out-of-stock matching master listings and9 listings
with unresolved/noncatalog model identities were retained outside the import.16 pages
had no recognized scoped replica declaration. This is not a fresh crawl of all928
Iranian URLs or proof that other shops have no copies.

The previous audit reader omitted the WooCommerce full product description and
Pelaza's Bakala product-attribute lists. `ProductFacts` now reads those exact scoped
sections, retaining paragraph/attribute boundaries and blocking related products,
footer/navigation/scripts. `seller-quality-v2` recognizes explicit master-Vietnamese/
Chinese and high-copy adjective wording, without classifying Court Master model names
or inferring a country from shipping/brand nationality. No whole-store claim grants a
product label; previously unresolved pages are never mass-approved automatically.

## Automatic price-only hypothesis, separate from seller claims

`PriceComparison.quality_hypothesis` is an additional server-owned output with basis
`observed_price_discrepancy_v1`, category `possible_replica`, confidence `uncalibrated`
and authentication `unverified`. The visible label is **احتمال نسخهٔ غیراصل** and
explicitly says that discounts/product differences remain possible. It is not a
calibrated probability, an original/master/high-copy grade or an AI certificate.

The hypothesis appears only after the existing comparator admits fresh positive
in-stock exact-model/compatible observations, fresh FX, at least3 distinct normalized
store domains and acceptable median/MAD dispersion, and the domestic/foreign median
ratio is below0.5. Existing thresholds, identity/variant/currency/freshness/source guards
are unchanged; equal/high prices never imply original. Missing/expired evidence yields
no hypothesis. The previous `quality_category=unknown`, no-country restriction and
price-only LLM abstention gold remain intact. Seller declarations are never overwritten.

OfferQualityPreview renders seller wording and this explicitly labelled price hypothesis
separately. Full assumptions and source prices remain on the separate evidence page.
No model/provider call occurs on page load; the existing optional paid route stays
explicit-click and bounded. No new paid-model budget was requested or consumed.
The newly admitted models currently lack3 fresh eligible foreign references, so no
unfounded runtime price hypothesis was manufactured to populate their rows.

## Verification

- Before fixes, two manual regressions reproduced missed description evidence and
  the absent separate price hypothesis (2failed/54passed).
- `make check`:818backend tests/118.33s +61front, architecture/secrets,
  Ruff/mypy, ESLint/TypeScript and production build passed. Final backend820/114.05s
  passed after two added brand-country abstention cases. After the final semantic
  section fix,61front and lint/type/build passed again. Existing orbit626.41kB warning
  remains; mainJS482.68kB. Free v6.7 eval182/182 PASS/0calls/0cost; p50/p95=16.16/340.01ms.
  These are deterministic contracts, not live LLM or authenticity accuracy.
- Scoped final browser24/24 passed/38.8s at desktop/tablet/mobile, including
  actual admitted master/high-copy listings and separate synthetic price-hypothesis
  cases. The new test initially used the wrong market-button label; corrected to
  ایران. A subsequent accessibility check exposed the price hypothesis as a generic
  div; it is now a named section and the assertion remains intact. Actual mobile
  card/store screenshots were inspected after image/animation loading.
- All32 application tables were created and checked inside a random isolated schema
  before browser requests. Only public catalog data was copied; no private accounts,
  sessions, analytics or historical evaluation records were copied.
- Main API restarted after confirming no active evaluation; ready and evidence
  HTML200. All3 actual-model detail/offer responses200, with2+2master/1high-copy
  listings, claimed VN and0eligible price hypotheses at this checkpoint. Owned test
  servers/schema removed; main preview5173/API8000 and durable records retained.

No migration/dependency, embedding/re-ranking/prompt/graph change, global setting edit,
forced history rewrite or automatic publication. User authorized the five reviewed
records/four new links and a local implementation+MEMORY commit; no push/deployment.
