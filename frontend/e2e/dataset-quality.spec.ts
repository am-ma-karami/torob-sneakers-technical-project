import { test, expect } from "@playwright/test";
const report = {
  version: "synthetic-source-policy",
  generated_at: "2026-12-05T12:00:00Z",
  totals: {
    catalog_models: 10,
    domestic_listings: 7,
    linked_models: 3,
    eligible_snapshot_models: 1,
    missing_domestic_models: 7,
  },
  sources: [
    {
      source: "synthetic",
      retailer_id: "example.ir",
      retailer_name: "فروشگاه آزمایشی",
      listings: 7,
      eligible_snapshots: 1,
      refresh_snapshot: 6,
      review_exact_identity: 0,
      verify_price_currency: 0,
      unknown_quality: 7,
      unapproved_url: 0,
    },
  ],
  stored_vectors: { e5_text: 10, clip_text: 10, clip_image: 10 },
  model_roles: {
    semantic_text: { model: "E5" },
    appearance_and_text_fallback: { model: "CLIP" },
    intent_and_language: { model: "fixture" },
  },
  missing_examples: [{ id: 1, name: "Synthetic shoe", slug: "synthetic-shoe" }],
};

test("dataset panel distinguishes links from buying evidence, refreshes and fits the viewport", async ({
  page,
}, testInfo) => {
  let requests = 0;
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    expect(route.request().method()).toBe("GET");
    if (path === "/api/admin/session")
      return route.fulfill({
        json: {
          username: "synthetic",
          csrf_token: "synthetic",
          expires_at: "2027-01-01",
        },
      });
    if (path === "/api/admin/dataset") {
      requests++;
      return route.fulfill({ json: report });
    }
    return route.abort();
  });
  await page.goto("/admin?section=dataset");
  await expect(
    page.getByRole("heading", { name: "کیفیت منابع ایرانی" }),
  ).toBeVisible();
  const stats = page.getByLabel("پوشش مدل‌ها");
  await expect(stats).toBeVisible();
  await expect(
    stats.locator(".admin-stat").filter({ hasText: "مدل دارای لینک ایرانی" }),
  ).toContainText("3");
  await expect(
    stats
      .locator(".admin-stat")
      .filter({ hasText: "مدل با مشاهدهٔ معتبر خرید" }),
  ).toContainText("1");
  await expect(page.getByText(/این عدد تأیید لحظه‌ای/)).toBeVisible();
  const refresh = page.getByRole("button", { name: "به‌روزرسانی گزارش" });
  await expect(refresh).toBeEnabled();
  const beforeRefresh = requests;
  await refresh.focus();
  await page.keyboard.press("Enter");
  await expect.poll(() => requests).toBe(beforeRefresh + 1);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: `../.local/dataset-quality-${testInfo.project.name}.png`,
    fullPage: true,
  });
});
