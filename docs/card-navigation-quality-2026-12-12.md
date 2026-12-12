# Card navigation and foreign-source quality — 2026-12-12

The catalog card now has one native product link covering the photograph, score,
brand/category text, title, padding and measurements down to the divider. Comparison
remains an independent button outside that link. The area below the divider has only
one link, **شواهد کیفیت**; the former separate price link is now static text. No
nested links/buttons, article click handler, palette or product-data changes.
All short evidence links in cards and store rows use the same new label.

Foreign listings expose an independent `source_quality` estimate in the offers API.
`services/source_quality.py` owns seven manually reviewed exact-host profiles. Six
brand shops require the canonical shoe brand to match; Running Warehouse's own
stated authenticity policy is a different basis. Source references reviewed today:

| Exact host | Basis/source |
| --- | --- |
| www.adidas.de | [official store](https://www.adidas.de/en) |
| www.asics.com | [official store](https://www.asics.com/de/en-de/) |
| www.newbalance.de | [official store](https://www.newbalance.de/en/) |
| www.saucony.com | [brand store](https://www.saucony.com/en/home) |
| www.on.com | [brand URL guidance](https://www.on.com/de-de/faq/security-privacy) |
| www.merrell.com | [official store](https://www.merrell.com/US/en/home/) |
| www.runningwarehouse.com | [merchant authenticity policy](https://www.runningwarehouse.com/SupportCenter/OrderInfo/) |

A source-based result is visibly **اصل احتمالی**, never certified authenticity or a
product-specific seller declaration. Full source/date/methodology stay on the separate
evidence page. Seller original/master/high-copy/conflicting statements take priority.
Prices, country, merchant names, marketplaces, unreviewed sources and opaque affiliate
links never independently grant an original label. An explicit affiliate destination
must pass the existing source-owned URL allowlist; ambiguous multiple destinations,
brand mismatches, model-listing pages and reviews outside the90-day window abstain.
There is no network/model request on page load. The profile review deadline is
2027-03-12 inclusive; refresh only after reviewing the primary sources again.

Read-only audit of all7378 foreign listings in the isolated public-catalog snapshot:
232 source estimates across223 models (16official-brand,216merchant-policy);7146 lack
sufficient source evidence and remain unverified. These counts do not measure physical
authenticity, current inventory, exact size/color or successful affiliate resolution.
Iranian seller/price evidence and its existing classification guards remain unchanged.
Model summaries still describe Iranian listings; foreign estimates do not silently
become a model-wide authenticity label. No migration/dependency/import/vector writes.

## Verification

- Before implementation, the card regression found6 links instead of2.
- `make check`:808 backend tests/113.18s,60 frontend tests; architecture/secrets,
  Ruff/mypy, ESLint/TypeScript and production build passed. Existing orbit626.41kB
  warning remains; mainJS482.68kB.
- New source tests manually specify exact hosts, brand mismatch, lookalikes, spoofed
  identities, marketplace abstention, country independence, redirect ambiguity,
  expired/future reviews, product-claim priority, source-policy attribution and the
  actual offers API response. All20 source contracts reran successfully after making
  the API fixture date independent of calendar expiry; fixed-date expiry cases stay
  intact. No automatically generated gold or relaxed judge.
- Existing offline v6.7 suite:182/182 PASS,0calls/0cost; p50/p95=17.32/386.72ms.
  This is a deterministic contract result, not live LLM or authenticity accuracy.
- Browser final:39/39 scoped scenarios passed/1.2min, across desktop/tablet/mobile.
- Actual390px/1440px catalog screenshots inspected;2 links per card and no page overflow.
- All32 application tables were created and checked inside the exact random test
  schema before requests. No public admin/session/analytics tables copied. Initial
  browser invocation used the wrong working directory and could not launch browsers;
  the correctly rooted run exposed obsolete brand-link assertions after the requested
  navigation change. Those still assert adidas/Nike on the now-static brand text.
  A mobile corner hit was outside the visibly rounded image; the sample now tests
  actual visible padding, without forced clicks or bypassing hit testing.
- Temporary servers and exact random schema removed; main catalog/quality counts
  preserved. Main API restarted after confirming no active evaluation; ready and
  evidence HTML200. The pictured New Balance2002R foreign-offer API returned200
  with13 rows and the new estimate field; none meet the reviewed source rules. Main
  local preview5173/API8000 retained.

No paid API call, automatic quality inference billing, new seller claim, current-price
refresh or public deployment. This task authorizes a local commit only, no push.
