import { test, expect } from "@playwright/test";

test("the entire upper card opens the shoe; only quality evidence links below the divider", async ({
  page,
}) => {
  const path = "/shoes?q=EVO%20SL";
  for (const selector of [
    ".card-image-wrap",
    ".card-meta",
    ".card-title",
    ".card-measurements",
    ".card-primary-body",
  ]) {
    await test.step(`upper hit region ${selector}`, async () => {
      await page.goto(path);
      const card = page.locator(".shoe-card").first();
      const product = card.getByRole("link", {
        name: "بررسی adidas Adizero EVO SL",
        exact: true,
      });
      await expect(product).toBeVisible();
      const target = card.locator(selector);
      await target.scrollIntoViewIfNeeded();
      // Blank/padded space must behave exactly like the label or photograph.
      await target.click({
        position:
          selector === ".card-image-wrap" ? { x: 12, y: 24 } : { x: 4, y: 4 },
      });
      await expect(page).toHaveURL(/\/shoes\/adidas-adizero-evo-sl$/);
    });
  }
  await page.goto(path);
  const card = page.locator(".shoe-card").first();
  await expect(card).toBeVisible();
  const lower = card.locator(".card-secondary");
  await expect(lower.getByRole("link")).toHaveCount(1);
  await lower.locator(".geometry-tag").click();
  await expect(page).toHaveURL(/\/shoes\?q=EVO%20SL$/);
  await card
    .getByRole("button", {
      name: "افزودن adidas Adizero EVO SL به مقایسه",
      exact: true,
    })
    .click();
  await expect(page).toHaveURL(/\/shoes\?q=EVO%20SL$/);
  await expect(
    card.getByRole("button", {
      name: "حذف adidas Adizero EVO SL از مقایسه",
      exact: true,
    }),
  ).toHaveAttribute("aria-pressed", "true");
  await lower.getByRole("link", { name: "شواهد کیفیت" }).click();
  await expect(page).toHaveURL(/\/shoes\/adidas-adizero-evo-sl\/evidence$/);
});

test("foreign source estimates are visibly qualified and evidence remains separately sourced", async ({
  page,
}) => {
  let paid = 0;
  page.on("request", (r) => {
    if (r.url().includes("quality-estimate")) paid++;
  });
  await page.route("**/api/shoes/adidas-adizero-evo-sl/offers?**", (route) =>
    route.fulfill({
      json: {
        shoe_id: 40586,
        page: 1,
        pages: 1,
        total: 1,
        page_size: 6,
        market_counts: { foreign: 1 },
        items: [
          {
            key: "a".repeat(64),
            variant_key: null,
            retailer: "adidas",
            market: "foreign",
            country: "DE",
            currency: "EUR",
            price: 150,
            url: "https://www.adidas.de/product/ABC123.html",
            source: "RunRepeat",
            snapshot: null,
            colorway: null,
            freshness: "expired",
            availability: "unknown",
            source_quality: {
              category: "original",
              basis: "official_brand",
              authentication: "unverified",
              source_url: "https://www.adidas.de/en",
              reviewed_on: "2026-12-12",
              message: "اصل احتمالی · برآورد از فروشگاه رسمی برند",
            },
          },
        ],
      },
    }),
  );
  await page.goto("/shoes/adidas-adizero-evo-sl");
  const stores = page.getByRole("region", { name: "قیمت و فروشگاه‌ها" });
  await expect(
    stores.getByText("اصل احتمالی · برآورد از فروشگاه رسمی برند"),
  ).toBeVisible();
  await expect(stores.getByText(/قیمت ثبت‌شده قدیمی/)).toBeVisible();
  await stores
    .locator(".store-offer")
    .getByRole("link", { name: "شواهد کیفیت" })
    .click();
  const evidence = page.getByRole("region", { name: "برآورد کیفیت منبع" });
  await expect(
    evidence.getByText("اصل احتمالی · برآورد از فروشگاه رسمی برند"),
  ).toBeVisible();
  await expect(
    evidence.getByRole("link", { name: "منبع مبنای برآورد" }),
  ).toHaveAttribute("href", "https://www.adidas.de/en");
  await expect(evidence.getByText(/مستقلاً تأیید نشده/)).toBeVisible();
  expect(paid).toBe(0);
});
