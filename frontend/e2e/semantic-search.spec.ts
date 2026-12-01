import { expect, test } from "@playwright/test";
const selectMode = (page: import("@playwright/test").Page, name: string) =>
  page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name, exact: false })
    .click();

test("@live hybrid search keeps typed filters and nine comparable grounded results", async ({
  page,
}, info) => {
  test.skip(process.env.RAD_E2E_LIVE !== "1" || process.env.RAD_E2E_ALLOW_PAID !== "I_ACCEPT_BOUNDED_PAID_TESTS", "Live provider tests require explicit acknowledgement");
  test.setTimeout(90000);
  await page.goto("/finder");
  await selectMode(page, "جست‌وجوی ترکیبی");
  await page.getByLabel("افزودن برند").selectOption("adidas");
  let requests = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/api/search")) requests++;
  });
  await page
    .getByLabel("کفش مورد نظرت را توصیف کن")
    .fill("کفش سبک برای دویدن روی آسفالت");
  expect(requests).toBe(0);
  const response = page.waitForResponse("**/api/search");
  await page
    .getByRole("button", { name: "پیدا کردن بهترین گزینه‌ها", exact: true })
    .click();
  const result = await response;
  expect(result.status()).toBe(200);
  expect(result.request().postDataJSON()).toMatchObject({
    mode: "hybrid",
    hard_filters: { brand: ["adidas"] },
    preferences: {},
    limit: 9,
  });
  await expect(page.locator(".finder-grid .shoe-card")).toHaveCount(9);
  expect(requests).toBe(1);
  await page.locator(".finder-grid .compare-add").first().click();
  await expect(
    page.locator(".finder-grid .compare-add").first(),
  ).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".match-explanation p").first()).not.toBeEmpty();
  await expect(page.locator(".finder-scoreline bdi").first()).toHaveAttribute(
    "dir",
    "ltr",
  );
  await expect(page.locator("#finder-results")).not.toContainText("پوشش داده");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: `../.local/hybrid-advisor-regression-${info.project.name}.png`,
    fullPage: true,
  });
});

test("hybrid errors and manual-only fallback remain explicit", async ({
  page,
}) => {
  await page.goto("/finder");
  await selectMode(page, "جست‌وجوی ترکیبی");
  await page.getByLabel("افزودن برند").selectOption("adidas");
  await page.getByLabel("کفش مورد نظرت را توصیف کن").fill("کفش نرم");
  await page.route("**/api/search", (route) =>
    route.fulfill({ status: 503, body: "{}" }),
  );
  await page
    .getByRole("button", { name: "پیدا کردن بهترین گزینه‌ها", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("ارتباط با کاتالوگ");
  await page.unroute("**/api/search");
  await page.route("**/api/search", (route) =>
    route.fulfill({
      json: { items: [], mode: "hybrid", status: "manual_filter_only" },
    }),
  );
  await page
    .getByRole("button", { name: "پیدا کردن بهترین گزینه‌ها", exact: true })
    .click();
  await expect(
    page.getByText("متن درخواست بررسی نشد", { exact: false }),
  ).toBeVisible();
});

test("mode drafts survive switching and manual mode excludes advisor text", async ({
  page,
}) => {
  await page.goto("/finder");
  await selectMode(page, "جست‌وجوی پیشرفته");
  await page.getByLabel("افزودن برند").selectOption("adidas");
  await selectMode(page, "مشاور هوشمند");
  await expect(page.locator(".advisor-panel")).toBeVisible();
  await expect(page.locator(".finder-form")).toHaveCount(0);
  await page.locator("#advisor-query").fill("کفش سبک برای دویدن روی آسفالت");
  await selectMode(page, "جست‌وجوی ترکیبی");
  await expect(page.locator("#semantic-query")).toHaveValue(
    "کفش سبک برای دویدن روی آسفالت",
  );
  await expect(
    page.getByRole("button", { name: "حذف برند adidas" }),
  ).toBeVisible();
  await selectMode(page, "جست‌وجوی پیشرفته");
  const response = page.waitForResponse("**/api/search");
  await page
    .getByRole("button", { name: "پیدا کردن کفش مناسب", exact: true })
    .click();
  expect((await response).request().postDataJSON()).toMatchObject({
    mode: "advanced",
    q: "",
    hard_filters: { brand: ["adidas"] },
  });
  await expect(page.locator(".match-explanation h3")).toHaveCount(0);
});
