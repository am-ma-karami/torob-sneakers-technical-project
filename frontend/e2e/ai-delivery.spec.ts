import { test, expect } from "@playwright/test";

test("cards and comparison are usable while the optional explanation is pending", async ({
  page,
}) => {
  const actual = await page.request.get("/api/catalog?page_size=9");
  const catalog = await actual.json();
  const expectedCards = Math.min(9, catalog.total);
  expect(catalog.items).toHaveLength(expectedCards);
  await page.route("**/api/search", async (route) => {
    expect(route.request().postDataJSON().defer_explanation).toBe(true);
    await route.fulfill({
      json: {
        items: catalog.items.slice(0, 9),
        mode: "hybrid",
        status: "ok",
        explanation_job_id: "00000000-0000-4000-8000-000000000001",
      },
    });
  });
  let finish: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    finish = resolve;
  });
  await page.route("**/api/search/explanation/*", async (route) => {
    await gate;
    await route.fulfill({ json: { status: "unavailable" } });
  });
  await page.goto("/finder");
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "جست‌وجوی ترکیبی", exact: false })
    .click();
  await page.getByLabel("افزودن برند").selectOption("adidas");
  await page.getByLabel("کفش مورد نظرت را توصیف کن").fill("کفش نرم");
  await page
    .getByRole("button", { name: "پیدا کردن بهترین گزینه‌ها", exact: true })
    .click();
  try {
    await expect(page.locator(".finder-grid .shoe-card")).toHaveCount(expectedCards);
    await expect(
      page.getByText("کفش‌ها آماده‌اند؛ توضیح مستند در حال آماده شدن است…"),
    ).toBeVisible();
    await page.locator(".finder-grid .compare-add").first().click();
    await expect(
      page.locator(".finder-grid .compare-add").first(),
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  } finally {
    finish();
  }
  await expect(
    page.getByText("توضیح تکمیلی در دسترس نیست؛", { exact: false }),
  ).toBeVisible();
  await expect(page.locator(".finder-grid .shoe-card")).toHaveCount(expectedCards);
});
