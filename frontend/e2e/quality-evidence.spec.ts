import { test, expect } from "@playwright/test";

const summary = {
  status: "mixed",
  scope: "iran_listings",
  authentication: "unverified",
  categories: [
    { category: "original", listings: 1 },
    { category: "master_quality", listings: 1 },
    { category: "high_copy", listings: 1 },
  ],
  total_listings: 4,
  unknown_listings: 1,
  conflicting_listings: 0,
  stale_listings: 0,
  disclaimer: "فقط گفته فروشنده",
};

test("quality is visible on the card and first product heading with separate listing evidence", async ({
  page,
}) => {
  let paidRequests = 0;
  page.on("request", (request) => {
    if (request.url().includes("quality-estimate")) paidRequests++;
  });
  await page.route("**/api/catalog?**", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    data.items = data.items.map((item: object) => ({
      ...item,
      quality_summary: summary,
    }));
    await route.fulfill({ json: data });
  });
  await page.route("**/api/shoes/adidas-adizero-evo-sl", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    data.summary.quality_summary = summary;
    await route.fulfill({ json: data });
  });
  await page.goto("/shoes?q=EVO%20SL");
  const card = page.locator(".shoe-card").first();
  await expect(card.getByText("مستر کوالیتی", { exact: true })).toBeVisible();
  await expect(card.getByText("های‌کپی", { exact: true })).toBeVisible();
  await expect(card.getByText(/1 درگاه نامشخص/)).toBeVisible();
  await expect(
    card.getByRole("link", { name: "شواهد هر درگاه" }),
  ).toHaveAttribute("href", "/shoes/adidas-adizero-evo-sl#stores");
  await card
    .getByRole("link", { name: "بررسی adidas Adizero EVO SL", exact: true })
    .click();
  const heading = page.locator(".product-heading");
  await expect(
    heading.getByText("مستر کوالیتی", { exact: true }),
  ).toBeVisible();
  const bounds = await heading.locator(".quality-summary").boundingBox();
  expect(bounds!.y).toBeLessThan(page.viewportSize()!.height);
  await heading.getByText("جزئیات شواهد و محدودیت‌ها").click();
  await expect(heading.getByText(/عملکرد نسخهٔ مستر یا های‌کپی/)).toBeVisible();
  expect(paidRequests).toBe(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});

test("unclassified real catalog entries explicitly remain unknown", async ({
  page,
}) => {
  await page.route("**/api/catalog?**", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    data.items = data.items.map((item: object) => ({
      ...item,
      quality_summary: {
        ...summary,
        status: "unknown",
        categories: [],
        unknown_listings: 4,
      },
    }));
    await route.fulfill({ json: data });
  });
  await page.goto("/shoes?q=EVO%20SL");
  const card = page.locator(".shoe-card").first();
  await expect(card.getByText("نامشخص؛ مدرک کافی ثبت نشده")).toBeVisible();
  await expect(card.locator(".quality-claim")).toHaveCount(0);
});
