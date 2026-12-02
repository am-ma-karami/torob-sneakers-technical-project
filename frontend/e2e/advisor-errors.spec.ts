import { test, expect } from "@playwright/test";

// Synthetic advisor API responses: this journey must not invoke a real model.
test("invalid interpretation preserves the draft and asks for editing without retrying paid work", async ({
  page,
}) => {
  const state = {
    version: 0,
    phase: "collecting",
    messages: [],
    question: null,
    conflicts: [],
    requirements: {
      hard_filters: {},
      preferences: {},
      unsupported_requirements: [],
    },
    result: null,
    result_at: null,
    expires_at: "2099-01-01",
    turns_remaining: 24,
  };
  const requests: { request_id: string; message: string }[] = [];
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path === "/api/advisor/session") return route.fulfill({ json: state });
    if (path === "/api/advisor/turn") {
      requests.push(request.postDataJSON());
      if (requests.length === 1)
        return route.fulfill({
          status: 422,
          json: {
            error: {
              code: "http_error",
              message:
                "برداشت مدل قابل تأیید نبود؛ لطفاً درخواست را روشن‌تر بنویس.",
            },
          },
        });
      return route.fulfill({
        json: {
          ...state,
          version: 1,
          phase: "review",
          requirements: {
            ...state.requirements,
            preferences: { usage: "all-day wear" },
          },
        },
      });
    }
    if (request.method() === "GET") return route.continue();
    await route.abort();
    throw new Error(`Unexpected API mutation ${path}`);
  });
  await page.goto("/finder");
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "مشاور هوشمند", exact: false })
    .click();
  const input = page.locator("#advisor-query");
  const original = "یه کفش میخوام که بتونم روزانه بپوشم و به هر استایلی بیاد";
  await input.fill(original);
  await page
    .getByRole("button", { name: "ارسال به مشاور", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("روشن‌تر بنویس");
  await expect(input).toHaveValue(original);
  await expect(
    page.getByRole("button", {
      name: "تلاش دوباره برای همین پیام",
      exact: true,
    }),
  ).toHaveCount(0);
  expect(requests).toHaveLength(1);
  await input.fill("برای استفاده روزمره میخوام");
  await page
    .getByRole("button", { name: "ارسال به مشاور", exact: true })
    .click();
  await expect(page.locator("#advisor-review")).toBeVisible();
  expect(requests).toHaveLength(2);
  expect(requests[0].request_id).not.toBe(requests[1].request_id);
});
