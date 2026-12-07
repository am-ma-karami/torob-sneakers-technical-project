# Domestic purchase coverage and honest foreign fallback

Verified local development delivery on2026-12-05 (Asia/Tehran). This is a bounded
market-research batch, not proof that no Iranian seller exists for every remaining
model. Only products with primary-page purchasable in-stock variations were admitted;
foreign-order intermediaries, backorders and ambiguous editions were excluded.

## Research and applied data

104 public Store API pages across15 attempted domestic storefronts yielded9955
rows claiming stock. Exact-title and separately reviewed Persian aliases proposed
candidates; neither lexical matching nor AI could approve a listing on its own.
The initial131 Latin-name candidates represented56 uncovered models. Additional
Persian review found two eligible products after rejecting an Air Max270 React
candidate as a different edition. Fetching was bounded, no login/rate-limit bypass.

The search was incomplete for some sources: Mibest stopped at the20-page cap,
Noorafit at a size limit after13 pages, and four storefront endpoints returned HTML
or invalid content encodings. These failures mean unresolved coverage, not absence
of stock. Full reports and captured evidence remain private under
`.local/domestic-expansion-2026-12-05/`.

56 primary product pages were then reviewed for title, edition, active purchasable
variations, price and explicit currency. Four stayed out of this reviewed batch:
Forum Low/Vegan mismatch, Stan Smith/CS mismatch, unresolved Witness EP edition and
unresolved Made-in-USA996 vs the catalog reference. Other proposed mismatches
(On Cloud/Cloudmonster2, original vs newer numbered generations, Pro, Wide, Hike,
GTX and tester listings) were not approved. No canonical product or lab facts were
invented to make a source product fit.

| Store | Added product links |
| --- | ---: |
| RedKicks | 1 |
| NPStyle | 2 |
| Kafshesport | 10 |
| Mahabad Katoni | 3 |
| Padoon | 4 |
| PLKicks | 1 |
| Noorafit | 5 |
| Original Rahrow | 23 |
| Sin Sneakers | 3 |
| Total | 52 |

These links gave28 models their first Iranian link: domestic model coverage
**351 →379 of1167**, leaving**788** without a domestic link. Domestic offers
**876 →928**, total offers**13075 →13127**, `ShoeStoreLinks` domestic/foreign counts
**928/7375**. All1167 models already had at least one real foreign CSV link.
Historical domestic links are not all verified available today.

Examples of new coverage: Nike Free Metcon6, Jordan Zion4, New Balance Coco CG2,
Brooks Ghost17/Hyperion Max2/Glycerin21, ASICS GT200013, adidas Supernova Solution2
and New Balance204L. Sources are product-level snapshots, not exact catalog color/
size mappings. All prices retain IRT units; a single active primary variation price
is used. The Zion4 page price differed from the Store API; the primary page amount
was retained with both values in the private audit. No installment amount or range
minimum masquerades as an exact price.

The three new exact-host registry entries are `noorafit.com`, `originalrahrow.com`
and `sinsneaker.com`. Domestic context was reviewed separately from manufacturing
origin using seller contact/store/dispatch information and finite in-stock product
claims. For example, [Noorafit's contact page](https://noorafit.com/contact-us/)
identifies its Shiraz storefront and [Sin Sneakers](https://sinsneaker.com/) identifies
in-person sales in Qeshm. These are seller-sourced observations, not independent
physical warehouse or authenticity certification. No country was inferred from
price or brand nationality.

Only one of the52 new listings had a recognized explicit seller-originality
statement;51 remain unknown. Seller-country statements such as «محصول کشور ویتنام»
are retained independently of quality; they do not prove original or high copy.
That exact country phrase has a hand-written regression. See
[offer-quality.md](offer-quality.md) for claims, history and optional price hypotheses.

## Import safety and presentation

The actual importer was first executed inside a rolled-back transaction. A new
private pg_dump archive was created and its catalog validated with pg_restore
--list (not a full restore test). Offers and quality evidence were then admitted in
one transaction; all52 accepted,0 rejected. All13075 previous offer fingerprints
remained unchanged; source observations grew17814 →17866 and quality captures
408 →460. Repeat application changed neither counts, payloads nor history.
Catalog1167/measurements27048/variants3845 were preserved; no embeddings regenerated.
No raw datasets, pages or backups are tracked by Git.

`StoreOffers.tsx` now shows «گزینهٔ داخلی پیدا نشد» when the source's domestic
count is zero. Its accessible button switches to the existing foreign market.
Real foreign prices, availability/freshness and safe tracked redirects retain their
usual meaning. Nothing inserts a fake retailer, link, price or out-of-stock record.
If neither market has links, a quiet no-link message replaces a purchase CTA.
The all/foreign views retain real foreign rows; empty domestic view retains the
card. Counts remain API-owned and independent of pagination.

## Evaluation worker

The user explicitly authorized current API use and paid worker processing on
2026-12-05. The main local backend now enables the existing evaluation worker,
using the configured shared Metis adapter (`gpt-6-luna`); no key, provider, dependency
or quota was changed. The previous missing-permission block is resolved by this
new authorization. The queue was empty before restart. Each admin live run still
needs its durable max_calls value; enabling the worker is not an unlimited benchmark
or a model-quality claim. A startup free contract run completed116/116, confirming
that the worker consumes the queue. No paid calls were made by this delivery.

## Verification

585 backend tests and42 frontend unit tests passed. One existing frontend test
initially caught overly technical empty-state copy; the copy was improved without
weakening that test. Four mocked desktop/mobile browser journeys passed, including
keyboard activation, real-link routing, unchanged foreign stock and no page overflow.
All52 new offers were checked through the real loopback API for exact price, stock,
quality and redirect destination. Ruff/mypy110, ESLint, TypeScript, architectural
boundaries and credential checks passed; build keeps the existing3D chunk warning.
Source snapshots expire normally; this is not a continuous stock-refresh service.
