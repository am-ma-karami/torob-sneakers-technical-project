import { test, expect } from "@playwright/test";

const summary = {
  status: "mixed",
  scope: "iran_listings",
  authentication: "unverified",
  categories: [
    { category: "original", listings: 1 },
    { category: "master_quality", listings: 1 },
  ],
  total_listings: 3,
  unknown_listings: 1,
  conflicting_listings: 0,
  stale_listings: 0,
  disclaimer: "گفته فروشنده",
};

test("product photos and specifications precede a short evidence line beside buying options", async ({
  page,
}) => {
  let paid = 0;
  page.on("request", (r) => {
    if (r.url().includes("quality-estimate")) paid++;
  });
  await page.route("**/api/catalog?**", async (route) => {
    const r = await route.fetch();
    const data = await r.json();
    data.items = data.items.map((s: object) => ({
      ...s,
      quality_summary: summary,
    }));
    await route.fulfill({ json: data });
  });
  await page.route("**/api/shoes/adidas-adizero-evo-sl", async (route) => {
    const r = await route.fetch();
    const data = await r.json();
    data.summary.quality_summary = summary;
    await route.fulfill({ json: data });
  });
  await page.goto("/shoes?q=EVO%20SL");
  const card = page.locator(".shoe-card").first();
  await expect(
    card.getByText("اصل / مستر کوالیتی · به گفتهٔ فروشنده"),
  ).toBeVisible();
  await expect(
    card.getByText(/اصالت مستقل|مدرک کافی|درگاه نامشخص/),
  ).toHaveCount(0);
  expect(
    await card.evaluate(
      (el) =>
        !!(
          el
            .querySelector(".card-measurements")!
            .compareDocumentPosition(el.querySelector(".quality-summary")!) &
          Node.DOCUMENT_POSITION_FOLLOWING
        ),
    ),
  ).toBe(true);
  await card
    .getByRole("link", { name: "بررسی adidas Adizero EVO SL", exact: true })
    .click();
  await expect(page.locator(".product-heading h1")).toHaveText(
    "adidas Adizero EVO SL",
  );
  await expect(page.locator(".product-overview .quality-summary")).toHaveCount(
    0,
  );
  await expect(page.locator(".main-product-image")).toBeVisible();
  const stores = page.getByRole("region", { name: "قیمت و فروشگاه‌ها" });
  await stores.scrollIntoViewIfNeeded();
  await expect(
    stores.getByText("اصل / مستر کوالیتی · به گفتهٔ فروشنده"),
  ).toBeVisible();
  await expect(stores.locator(".offer-quality")).toHaveCount(0);
  await expect(
    stores.getByRole("button", { name: /حدس هوش مصنوعی/ }),
  ).toHaveCount(0);
  await expect(
    stores
      .locator(":scope > .quality-summary")
      .getByRole("link", { name: "شواهد کیفیت" }),
  ).toHaveAttribute("href", "/shoes/adidas-adizero-evo-sl/evidence");
  expect(paid).toBe(0);
});

test("mobile offer rows keep prices, stale warning and stock visible while evidence opens on its own page", async ({
  page,
}) => {
  const base = {
    variant_key: null,
    retailer: "فروشگاه آزمایشی",
    market: "iran",
    country: "IR",
    source: "ShoeStoreLinks",
    price: 2000000,
    price_toman: 2000000,
    currency: "IRT",
    url: "https://redkicks.ir/product/example/",
    colorway: null,
    snapshot: null,
    availability: "unknown",
    freshness: "expired",
    url_type: "direct_product",
    checked_at: "2026-12-01T10:00:00Z",
  };
  const items = [
    {
      ...base,
      key: "a".repeat(64),
      freshness: "fresh",
      availability: "in_stock",
      price_comparison: {
        status: "available",
        retailers: 3,
        listing_price_toman: 2000000,
        reference_median_toman: 10000000,
        ratio: 0.2,
        signal: "far_below_reference",
        message: "قیمت پایین‌تر است؛ دلیل اصالت نیست.",
        quality_hypothesis: {
          category: "possible_replica",
          basis: "observed_price_discrepancy_v1",
          confidence: "uncalibrated",
          authentication: "unverified",
          label: "احتمال نسخهٔ غیراصل",
          message: "مستر و های‌کپی از قیمت قابل تفکیک نیستند.",
        },
      },
    },
    {
      ...base,
      key: "b".repeat(64),
      quality: {
        category: "master_quality",
        basis: "seller_product_statement",
        country: "VN",
        evidence: ["مستر کوالیتی ویتنام"],
        source_url: base.url,
        captured_at: base.checked_at,
        stale: false,
        disclaimer: "گفته فروشنده",
      },
    },
  ];
  await page.route("**/api/shoes/adidas-adizero-evo-sl/offers?**", (r) =>
    r.fulfill({
      json: {
        shoe_id: 40586,
        items,
        total: 2,
        page: 1,
        pages: 1,
        page_size: 6,
        market_counts: { iran: 2, foreign: 0 },
      },
    }),
  );
  await page.goto("/shoes/adidas-adizero-evo-sl#stores");
  const rows = page.locator(".store-offer");
  await expect(rows).toHaveCount(2);
  await expect(
    rows.first().getByText("تحلیل قیمت: بسیار پایین‌تر از مرجع"),
  ).toBeVisible();
  await expect(
    rows.nth(1).getByText("مستر کوالیتی · به گفتهٔ فروشنده"),
  ).toBeVisible();
  await expect(rows.nth(1).locator(".store-stale-warning")).toBeVisible();
  await expect(
    rows.nth(1).getByText("موجودی را در فروشگاه بررسی کن"),
  ).toBeVisible();
  if (test.info().project.name === "mobile")
    expect((await rows.nth(1).boundingBox())!.height).toBeLessThan(360);
  await expect(page.locator(".offer-quality")).toHaveCount(0);
  await expect(
    rows.first().getByText("احتمال نسخهٔ غیراصل · برآورد احتمالی قیمت"),
  ).toBeVisible();
  await rows.first().getByRole("link", { name: "شواهد کیفیت" }).click();
  await expect(page).toHaveURL(/\/evidence\?market=all&page=1&offer=/);
  await expect(page.locator(".offer-quality").first()).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute(
    "content",
    "noindex,follow",
  );
  await expect(
    page
      .locator(".offer-quality")
      .first()
      .getByRole("region", { name: "تحلیل قیمت" }),
  ).toHaveText(/قیمت پایین‌تر/);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await expect(
    page
      .locator(".offer-quality")
      .first()
      .getByRole("region", { name: "حدس کیفیت از قیمت" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "بازگشت به قیمت و مشخصات کفش" }).click();
  await expect(
    page.getByRole("heading", { name: "قیمت و فروشگاه‌ها" }),
  ).toBeInViewport();
});

test("comparison color selection is short and fully fits its mobile control", async ({
  page,
}) => {
  await page.goto("/compare?ids=40586,41349");
  const select = page.getByRole("combobox", {
    name: "رنگ adidas Adizero EVO SL",
  });
  await expect(select).toBeVisible();
  await expect(select.locator('option[value=""]')).toHaveText("انتخاب رنگ");
  expect((await select.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  expect(await select.evaluate((el) => getComputedStyle(el).whiteSpace)).toBe(
    "nowrap",
  );
  const value = await select.locator("option").nth(1).getAttribute("value");
  await select.selectOption(value!);
  await expect(select).toHaveValue(value!);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
