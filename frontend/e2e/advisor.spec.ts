import { expect, test } from "@playwright/test";
const openAdvisor = async (page: import("@playwright/test").Page) => {
  await page.goto("/finder");
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "مشاور هوشمند", exact: false })
    .click();
  await expect(page.locator("#advisor-query")).toBeEnabled();
};

test("@live real advisor clarifies, preserves constraints, confirms and resumes on refresh", async ({
  page,
}, info) => {
  test.skip(process.env.RAD_E2E_LIVE !== "1" || process.env.RAD_E2E_ALLOW_PAID !== "I_ACCEPT_BOUNDED_PAID_TESTS", "Live provider tests require explicit acknowledgement");
  test.setTimeout(120000);
  await openAdvisor(page);
  let searches = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/api/search")) searches++;
  });
  await page.locator("#advisor-query").fill("برای دویدن کفش می‌خوام");
  let response = page.waitForResponse("**/api/advisor/turn");
  await page.locator("#advisor-query").press("Control+Enter");
  let data = await (await response).json();
  expect(data.phase).toBe("clarifying");
  expect(data.question.kind).toBe("priority");
  await expect(page.locator(".finder-grid .shoe-card")).toHaveCount(0);
  await page
    .getByRole("button", { name: "فضای جلوی پای جادار", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "تأیید و پیدا کردن کفش‌ها" }),
  ).toBeVisible();
  await expect(page.locator("#advisor-review")).toContainText("دویدن");
  await page.locator("#advisor-query").fill("وزنش بیشتر از ۲۵۰ گرم نباشه");
  response = page.waitForResponse("**/api/advisor/turn");
  await page
    .getByRole("button", { name: "ارسال به مشاور", exact: true })
    .click();
  data = await (await response).json();
  expect(data.phase).toBe("review");
  expect(data.requirements.hard_filters).toMatchObject({
    category: ["running-shoes"],
    weight_max: 250,
  });
  expect(data.requirements.preferences.width).toBe("wide");
  expect(data.result).toBeNull();
  await expect(page.locator("#advisor-review")).toContainText("250");
  response = page.waitForResponse("**/api/advisor/turn");
  await page.getByRole("button", { name: "تأیید و پیدا کردن کفش‌ها" }).click();
  data = await (await response).json();
  expect(data.phase).toBe("results");
  expect(data.result.status).toBe("ok");
  expect(data.result.items.length).toBe(9);
  expect(
    data.result.items.every((s: { weight_g: number }) => s.weight_g <= 250),
  ).toBe(true);
  await expect(page.locator(".finder-grid .shoe-card")).toHaveCount(9);
  expect(searches).toBe(0); // Confirmation reuses validated intent inside the advisor API.
  await page.locator(".finder-grid .compare-add").first().click();
  await expect(
    page.locator(".finder-grid .compare-add").first(),
  ).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "مشاور هوشمند", exact: false })
    .click();
  await expect(page.locator(".finder-grid .shoe-card")).toHaveCount(9);
  await expect(page.locator("#advisor-review")).toContainText("250");
  if (info.project.name === "desktop") {
    const ids = data.result.items.map(
      (s: { product_id: number }) => s.product_id,
    );
    await page
      .locator("#advisor-query")
      .fill("بین گزینه اول و دوم کدام سبک‌تر است؟");
    const followup = page.waitForResponse("**/api/advisor/turn");
    await page
      .getByRole("button", { name: "ارسال به مشاور", exact: true })
      .click();
    const next = await (await followup).json();
    expect(
      next.result.items.map((s: { product_id: number }) => s.product_id),
    ).toEqual(ids);
    expect(next.rag_response.claims.length).toBeGreaterThan(0);
    await expect(page.locator("#advisor-query")).toBeFocused();
    await page.locator(".grounded-answer summary").click();
    await expect(page.locator(".grounded-products a")).toHaveCount(2);
  }
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: `../.local/advisor-${info.project.name}.png`,
    fullPage: true,
  });
  const detail = page.locator(".finder-grid .card-title").first();
  const href = await detail.getAttribute("href");
  await detail.click();
  await expect(page).toHaveURL(new RegExp(href!));
});

test("@live advisor retries a lost response idempotently and reset clears stored state", async ({
  page,
}) => {
  test.skip(process.env.RAD_E2E_LIVE !== "1" || process.env.RAD_E2E_ALLOW_PAID !== "I_ACCEPT_BOUNDED_PAID_TESTS", "Live provider tests require explicit acknowledgement");
  test.setTimeout(90000);
  await openAdvisor(page);
  let first = true;
  let committedVersion = 0;
  await page.route("**/api/advisor/turn", async (route) => {
    if (!first) return route.continue();
    first = false;
    const response = await route.fetch();
    const data = await response.json();
    committedVersion = data.version;
    await route.abort("failed");
  });
  await page.locator("#advisor-query").fill("برای دویدن کفش سبک می‌خوام");
  await page
    .getByRole("button", { name: "ارسال به مشاور", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "تلاش دوباره برای همین پیام" }),
  ).toBeVisible();
  const response = page.waitForResponse("**/api/advisor/turn");
  await page
    .getByRole("button", { name: "تلاش دوباره برای همین پیام" })
    .click();
  expect((await (await response).json()).version).toBe(committedVersion);
  await expect(page.locator(".advisor-message.user")).toHaveCount(1);
  await page.getByRole("button", { name: "گفتگوی تازه", exact: true }).click();
  await expect(page.locator(".advisor-message.user")).toHaveCount(0);
  await page.reload();
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "مشاور هوشمند", exact: false })
    .click();
  await expect(page.locator(".advisor-message.user")).toHaveCount(0);
});

test("unavailable advisor retains draft and offers manual search", async ({
  page,
}) => {
  await openAdvisor(page);
  await page.route("**/api/advisor/turn", (route) =>
    route.fulfill({
      status: 503,
      json: {
        error: {
          message:
            "بررسی هوشمند موقتاً در دسترس نیست؛ نیازهای قبلی حفظ شده‌اند.",
        },
      },
    }),
  );
  await page.locator("#advisor-query").fill("کفش میخوام");
  await page
    .getByRole("button", { name: "ارسال به مشاور", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText(
    "نیازهای قبلی حفظ شده‌اند",
  );
  await expect(page.locator("#advisor-query")).toHaveValue("کفش میخوام");
  await page.getByRole("button", { name: "ادامه با جست‌وجوی پیشرفته" }).click();
  await expect(page.locator(".finder-form")).toBeVisible();
  await expect(page.locator(".advisor-panel")).toHaveCount(0);
});

test("advisor layout supports 375px, landscape and reduced motion", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  if (info.project.name === "mobile")
    await page.setViewportSize({ width: 375, height: 812 });
  await openAdvisor(page);
  await page.locator(".advisor-examples button").first().click();
  await expect(page.locator("#advisor-query")).not.toBeEmpty();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: `../.local/advisor-empty-${info.project.name}.png`,
    fullPage: true,
  });
  if (info.project.name === "mobile") {
    await page.setViewportSize({ width: 812, height: 375 });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  }
});

test("leaving a pending advisor cannot overwrite a newer hybrid draft", async ({
  page,
}) => {
  await openAdvisor(page);
  let release: (() => void) | undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/advisor/turn", async (route) => {
    await gate;
    await route.fulfill({ json: { phase: "review", version: 1 } });
  });
  await page.locator("#advisor-query").fill("کفش میخوام");
  const request = page.waitForRequest("**/api/advisor/turn");
  await page
    .getByRole("button", { name: "ارسال به مشاور", exact: true })
    .click();
  await request;
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "جست‌وجوی ترکیبی", exact: false })
    .click();
  await page.locator("#semantic-query").fill("این پیش‌نویس باید باقی بماند");
  const response = page.waitForResponse("**/api/advisor/turn");
  release?.();
  await (await response).finished();
  await page.evaluate(
    () =>
      new Promise<void>((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
      ),
  );
  await expect(page.locator("#semantic-query")).toHaveValue(
    "این پیش‌نویس باید باقی بماند",
  );
  await expect(page.locator(".advisor-panel")).toHaveCount(0);
});
