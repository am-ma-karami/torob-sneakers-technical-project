# Buying data and price evidence — 2026-12-07

This delivery covers the requested domestic-source refresh and reliable price/quality
comparison. It does not claim complete domestic coverage or independently authenticated
quality. Counts below are dated observations, not live inventory guarantees.

## Domestic refresh

The operator-selected cohort contains30 existing models, prioritizing walking/Nike
and other useful catalog models.69 existing Iranian listing URLs were considered:
66 pages were captured and3 requests failed. After identity, price and inventory
review,45 existing offers across26 models were refreshed.21 of the30 models have a
fresh, reviewed, positive-priced, in-stock domestic snapshot at this checkpoint.
The same eligibility query returned0 before this refresh on December7; the32 in
the December5 report was a historical observation whose snapshots had expired.

45 product-scoped seller-evidence captures were also recorded, including unknown
declarations.9 existing offers were quarantined without deleting their keys or
history:7 require independent proof of inventory inside Iran and2 have unresolved
edition mismatches (Gore-Tex versus base V2K Run; Next Nature versus base Air Force1).
Their current price is unknown, availability is unknown, snapshot expired and
match status requires review. This does not declare the real products out of stock.
The remaining15 cases require structured-price/source review or were unreachable.

No new domestic URLs/models were approved. Coverage remains379/1167 models with an
approved Iranian URL and788 without one. There are928 Iranian ShoeStoreLinks rows;
a URL count is not a count of purchasable, current offers. Failed access does not
prove that a product is absent from Iran.

## Foreign references and comparison

Two existing foreign observations were refreshed: Nike Motiva on Nike (stock unknown)
and adidas Adizero EVO SL on Shoebacca (in stock). Three reviewed EVO SL listings
were added from already approved hosts:

- [Start Fitness black](https://startfitness.co.uk/products/adidas-adizero-evo-sl-mens-running-shoes-black).
- [Start Fitness white](https://startfitness.co.uk/products/adidas-adizero-evo-sl-mens-running-shoes-white).
- [SportsShoes](https://www.sportsshoes.com/product/adi18486/adidas-adizero-evo-sl-men%27s-running-shoes).

Together with [Shoebacca](https://www.shoebacca.com/products/adizero-evo-sl-sb1158-ki9543),
these give4 usable observations from3 store domains for EVO SL. The actual SQL/API
comparison is available for3 refreshed Iranian EVO SL listings. At the sampled
exchange rate the foreign reference median was30,985,726toman and the domestic
ratios were1.3196,1.4520 and1.2583. These are sample receipts, not fixed current prices.
USD/EUR/GBP/AUD were refreshed through the existing TGJU free-market adapter;
the UI retains rate source and timestamp. Shipping and import costs are excluded.

The complete research batch planned87 page requests:85 attempted,72 captures,
13 errors,2 skipped after the retailer failure bound. These totals include the
69 domestic pages; they must not be presented as87 successful verifications.

`services/price_comparison.py` now uses `observed-foreign-price-median-v2`:

- Distinct retailer IDs on the same normalized store domain count as one source.
  Store-domain diversity does not certify independent corporate ownership.
- Explicit manufacturer-SKU, colorway, canonical-model or variant conflicts are
  excluded. `manufacturer_sku` is an optional reviewed payload field; an arbitrary
  retailer SKU is not automatically promoted into it. No schema migration was needed.
- Three store sources, fresh reviewed direct-product prices, in-stock snapshots and
  fresh FX remain mandatory. Retailer medians/MAD dispersion control and0.5/1.5
  discrepancy thresholds remain; no shoe ranking or Match Score formula changed.
- Returned evidence includes dated source URLs, currencies, amounts, toman conversions
  and scope. FX evidence is restricted to accepted references. Lists are bounded and
  disclose truncation. The UI shows links, times and model-level limitations.

The actual EVO SL scope is `model_level_size_color_unverified`: exact size/color
equivalence was not established. Seller originality/master/high-copy/country claims
remain separate from the statistical signal and the optional AI hypothesis. The
statistical result retains quality `unknown` and country `null`; price does not
authenticate a product. There is no trained or independently calibrated authenticity
classifier. Historical MSRP cannot substitute for a fresh store observation.

Optional paid inference remains a separate explicit-click action, at most one call,
and receives only controlled numeric comparison fields, not source HTML or links.
This task made **0 paid model calls** and did not evaluate that model's live output.

## Repeatable operations

`importers/snapshot_parser.py` extracts scoped JSON-LD product offers and product
attributes/short descriptions. It excludes unrelated products, ambiguous ranges,
conflicting available-variant prices and unknown units. Duplicate mobile headings
are handled. Raw capture hashes are checked against exact bytes, preserving CRLF;
tampering and source identity changes are rejected. Raw size labels do not invent
normalized size inventory. Unknown stock is not inferred from a visible size button.

`importers/refresh_stores.py` refreshes existing reviewed mappings, not new identities.
Default is dry run. New output directories must be under ignored `.local`; before
payloads, raw pages and review queues remain private. Fetching occurs outside the
write transaction. Partial source refreshes preserve absent records and observations;
older captures cannot overwrite newer observations. Changed headings need explicit
operator review of the exact captured hash. Uncertain local fulfillment stays out
of automatic Iranian refreshes. The existing bounded fetcher allows4 concurrent
requests/1 per retailer,12-second timeout,2MB body cap, approved public hosts, no
redirects/retries, and stops a retailer after3 failures.

Examples from the checkout root (choose a new output directory each time):

```sh
# Inspect only; no database mutation or model call.
make refresh-store-prices ARGS='--market iran --shoe-ids 39906 --limit 10 --due-only --output .local/store-check-NEW'
# Apply only to reviewed existing mappings that pass the guards.
make refresh-store-prices ARGS='--market iran --shoe-ids 39906 --limit 10 --due-only --apply --output .local/store-refresh-NEW'
# Optional local process; waits6h initially, then refreshes due snapshots.
make refresh-store-prices ARGS='--market iran --shoe-ids 39906 --limit 10 --apply --repeat-hours 6 --initial-delay --output .local/store-worker-NEW'
```

Four bounded local workers are running: the30-model domestic cohort (max60
listings/cycle), and EVO SL on Shoebacca, Start Fitness and SportsShoes (max6 each).
They check expired snapshots every6hours and initially wait one interval. Their
processes were verified alive; **a future scheduled cycle has not yet been observed**.
The normal source TTL is24hours, so due-only does not imply every price is reread
each6hours. Runtime FX auto-refresh is enabled hourly in the main API process.
No `.env` or global configuration was changed. These processes are not reboot-
persistent OS services; restart them deliberately after stopping/rebooting. Private
PID/log/cohort metadata is under `.local/commerce-2026-12-07/`.

Buying cards now default to `sort=buying`: SQL prioritizes reviewed, fresh,
in-stock, positive-price observations with available fresh FX, then toman price.
Old/unknown records remain visible with their limitations. The existing pure-price
sorts remain available; recommendation ranking is unchanged.

## Verification and delivery limits

Two price-reference bugs were reproduced before repair: duplicate-domain feeds
counting as3 stores and explicit manufacturer-SKU conflicts passing eligibility.
Buying-order tests also reproduced expired-cheap data preceding current inventory.
Parser/import tests cover ambiguous offers, product scope, missing units, stock,
identity changes, source ownership, history/idempotency and exact capture hashes.

| Fresh check | Actual result |
| --- | --- |
| `make check` |708 backend tests/69.10s;48 frontend tests; architecture/secrets/Ruff/mypy/ESLint/TypeScript/build passed |
| `make eval-offline` |162/162 contracts; run `4b55d74c-c897-4a9c-b2e2-ee7006e68a99`;0 provider calls; gate pass; target p50/p95=4.19/381.12ms |
| Scoped isolated Playwright store/quality/dataset paths |15/15 in20.5s, desktop/tablet/mobile;0 paid calls |
| Actual main-product browser at1440px and390px |HTTP200;4 dated references/3 domains and FX visible;0 JavaScript errors/overflow;0 paid calls |
| Read-only catalog report |1167 shoes,27048 measurements,3845 variants,13130 offers; ShoeStoreLinks8306=928 Iranian+7378 foreign |
| Cleanup |Only task-owned isolated8001/5174 servers, exact random test schema and synthetic credential files removed; main8000/5173, catalog and durable evaluation history retained |

An initial scoped browser run had3 failures because it still requested the old
`price_toman` default; expectations were updated to verify `buying` and fresh first
rows, then the complete15-test scope passed. The previous135-test whole-browser run
is historical, not rerun here. Known626k Three.js build chunk warning remains.

All13127 earlier offer keys and historical observations were preserved; only3 new
foreign keys were added. There were no vector writes, dependency changes or migrations;
head remains011. The latest full live advisor gate remains111/112 FAIL before the
December5 focused repair; the162 free contracts do not prove current live-model
accuracy. This turn did not authorize or execute another paid evaluation, commit,
push or production deployment. Next data work is exact reviewed domestic expansion
for the788 gaps and independently reviewed size/quality labels, not guessed coverage.
