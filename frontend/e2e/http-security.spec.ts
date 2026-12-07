import { test, expect } from "@playwright/test";

test("browser and API boundaries reject cross-origin AI and unauthenticated admin access", async ({ page }) => {
  const response = await page.goto("/brands");
  expect(response?.status()).toBe(200);
  expect(response?.headers()["x-frame-options"]).toBe("DENY");
  expect(response?.headers()["x-content-type-options"]).toBe("nosniff");
  await expect(page.getByRole("heading", { name: "همه برندها", exact: true })).toBeVisible();
  const admin = await page.request.get("/api/admin/observability");
  expect(admin.status()).toBe(401);
  expect(admin.headers()["cache-control"]).toBe("no-store");
  expect(admin.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  const search = await page.request.post("/api/search", {
    headers: { Origin: "https://untrusted.example" },
    data: { mode: "advisor", q: "کفش پیاده روی" },
  });
  expect(search.status()).toBe(403);
  const session = await page.request.get("/api/advisor/session", {
    headers: { Origin: "https://untrusted.example" },
  });
  expect(session.status()).toBe(403);
  expect(session.headers()["set-cookie"]).toBeUndefined();
});

test("catalog treats a script-looking search as text and preserves navigation", async ({ page }) => {
  const payload = '<img src=x onerror="window.__rad_xss=true">';
  await page.goto(`/shoes?q=${encodeURIComponent(payload)}`);
  const input = page.getByRole("searchbox", { name: /جستجوی کفش/ });
  await expect(input).toHaveValue(payload);
  expect(await page.evaluate(() => (window as unknown as Record<string, unknown>).__rad_xss)).toBeUndefined();
  await expect(page.locator('img[onerror]')).toHaveCount(0);
  await expect(page.getByRole("navigation", { name: "ناوبری اصلی" })).toBeVisible();
});
