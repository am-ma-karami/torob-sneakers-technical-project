import { test, expect } from "@playwright/test";

test("missing domestic option links to real foreign offers without changing availability", async ({
  page,
}) => {
  const foreign = {
    key: "f".repeat(64),
    variant_key: null,
    retailer: "فروشگاه خارجی آزمایشی",
    market: "foreign",
    country: "DE",
    price: 99,
    currency: "EUR",
    price_toman: null,
    url: "https://www.adidas.de/product",
    source: "ShoeStoreLinks",
    colorway: null,
    snapshot: null,
    availability: "out_of_stock",
    freshness: "fresh",
    url_type: "direct_product",
  };
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.pathname.endsWith("/offers")) {
      const iran = url.searchParams.get("market") === "iran";
      return route.fulfill({
        json: {
          shoe_id: 40586,
          items: iran ? [] : [foreign],
          total: iran ? 0 : 1,
          page: 1,
          pages: iran ? 0 : 1,
          page_size: 6,
          market_counts: { iran: 0, foreign: 1 },
        },
      });
    }
    if (request.method() !== "GET") return route.abort();
    return route.continue();
  });
  await page.goto("/shoes/adidas-adizero-evo-sl#stores");
  const stores = page.getByRole("region", { name: "قیمت و فروشگاه‌ها" });
  await stores.scrollIntoViewIfNeeded();
  await expect(
    stores.getByRole("heading", { name: "گزینهٔ داخلی پیدا نشد" }),
  ).toBeVisible();
  await stores.getByRole("button", { name: /^ایران/ }).click();
  await expect(stores.locator(".store-offer")).toHaveCount(0);
  const fallback = stores.getByRole("button", {
    name: "دیدن فروشگاه‌های خارجی",
  });
  await fallback.focus();
  await page.keyboard.press("Enter");
  await expect(
    stores.getByRole("button", { name: /^خارج از ایران/ }),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(stores.getByText("ناموجود در آخرین بررسی")).toBeVisible();
  await expect(
    stores.getByRole("link", { name: "مشاهده در فروشگاه خارجی آزمایشی" }),
  ).toHaveAttribute("href", `/api/out/40586/${foreign.key}`);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
