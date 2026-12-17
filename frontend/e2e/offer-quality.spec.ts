import { test, expect } from "@playwright/test";
import path from "node:path";

test("seller quality, country and price analysis stay visibly separate", async ({
  page,
}, info) => {
  let guesses = 0;
  const base = {
    variant_key: null,
    retailer: "فروشگاه آزمایشی",
    market: "iran",
    country: "IR",
    source: "ShoeStoreLinks",
    price: 2500000,
    price_toman: 2500000,
    currency: "IRT",
    url: "https://redkicks.ir/product/example/",
    colorway: null,
    snapshot: null,
    availability: "unknown",
    freshness: "expired",
    url_type: "direct_product",
  };
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const pathname = new URL(request.url()).pathname;
    if (pathname.endsWith("/quality-estimate")) {
      guesses++;
      return route.fulfill({
        json: {
          status: "estimated",
          category: "unknown",
          inputs: {},
          model: "fake",
          message: "قیمت به‌تنهایی برای تأیید اصالت کافی نیست.",
        },
      });
    }
    if (pathname.endsWith("/offers"))
      return route.fulfill({
        json: {
          shoe_id: 40586,
          page: 1,
          pages: 1,
          page_size: 6,
          total: 2,
          market_counts: { iran: 2 },
          items: [
            {
              ...base,
              key: "a".repeat(64),
              quality: {
                category: "high_copy",
                basis: "seller_product_statement",
                country: "VN",
                evidence: ["کیفیت: های کپی ویتنام"],
                source_url: base.url,
                captured_at: "2026-12-01T10:00:00Z",
                stale: false,
                disclaimer: "گفتهٔ فروشنده است؛ تأیید مستقل اصالت نیست.",
              },
            },
            { ...base, key: "b".repeat(64) },
          ],
        },
      });
    if (request.method() !== "GET") return route.abort();
    return route.continue();
  });
  await page.goto("/shoes/adidas-adizero-evo-sl/evidence");
  const stores = page.getByRole("region", { name: "قیمت و فروشگاه‌ها" });
  await stores.scrollIntoViewIfNeeded();
  await expect(stores.getByText("کیفیت: های‌کپی")).toBeVisible();
  await expect(stores.getByText("کشورِ ذکرشده: ویتنام")).toBeVisible();
  await stores.getByText("متن و منبع ادعای فروشنده").click();
  await expect(stores.getByText(/مدل مرجع اصلی/)).toBeVisible();
  expect(guesses).toBe(0);
  // Both declared and unknown listings allow an independent price hypothesis.
  await expect(stores.getByRole("button", { name: /مشاهدهٔ تحلیل قیمت/ })).toHaveCount(2);
  const declared = stores.locator(".store-offer").filter({ hasText: "کیفیت: های‌کپی" });
  const guess = declared.getByRole("button", { name: /مشاهدهٔ تحلیل قیمت/ });
  expect((await guess.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await guess.click();
  await expect(stores.getByText("اصالت از قیمت: نامشخص")).toBeVisible();
  expect(guesses).toBe(1);
  await expect(declared.getByText("کیفیت: های‌کپی")).toBeVisible();
  await expect(declared.getByText("کشورِ ذکرشده: ویتنام")).toBeVisible();
  await expect(stores.getByRole("button", { name: /مشاهدهٔ تحلیل قیمت/ })).toHaveCount(1);
  expect(await stores.textContent()).not.toMatch(/[۰-۹٠-٩]/);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await stores.screenshot({
    path: path.resolve(
      process.cwd(),
      `../.local/offer-quality-${info.project.name}.png`,
    ),
  });
});
