import { test, expect } from "@playwright/test";

for (const path of ["/about", "/brands", "/shoes/adidas-adizero-evo-sl"]) {
  test(`cold loading keeps the footer below the viewport: ${path}`, async ({ page }) => {
    await page.route(/\/api\/(shoes\/adidas-adizero-evo-sl|taxonomy)/, async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 600));
      await route.continue();
    });
    const response = await page.goto(path);
    expect(response?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(await page.locator(".site-footer").evaluate((e) => e.getBoundingClientRect().top))
      .toBeGreaterThanOrEqual((page.viewportSize()?.height ?? 0) - 2);
    await expect(page.locator(".loading-block")).toHaveCount(0);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  });
}
