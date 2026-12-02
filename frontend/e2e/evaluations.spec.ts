import { test, expect } from "@playwright/test";

// Synthetic UI fixtures, not real model measurements or credentials.
const id = "00000000-0000-4000-8000-000000000009";
const report = {
  id,
  status: "completed",
  mode: "contract",
  profile: "regression",
  suite_version: "browser-fixture",
  suite_hash: "s".repeat(64),
  code_hash: "c".repeat(64),
  evaluator_hash: "e".repeat(64),
  corpus_hash: "d".repeat(64),
  provenance: {
    commit: "browser-fixture",
    dirty: true,
    model: "fixture-model",
    prompt_hash: "p".repeat(64),
  },
  repetitions: 1,
  max_calls: 0,
  completed: 1,
  total: 1,
  cancel_requested: false,
  created_at: "2026-11-29T10:00:00Z",
  summary: {
    quality_score: 100,
    wall_ms: 1000,
    cost: {
      amount: 0,
      currency: "USD",
      status: "no_provider_calls",
      unknown_calls: 0,
    },
    target_p95_ms: 100,
    grading_p95_ms: 1,
    task_scores: { reference: { selected: 1, passed: 1, score: 100 } },
    gate: "pass",
    coverage: 1,
    pass_rate: 1,
    calls: 0,
    critical_failures: [],
    p95_ms: 100,
  },
  suite_snapshot: [
    {
      id: "browser_reference",
      title: "ارجاع اول و سوم · نمونهٔ آزمایشی مرورگر",
      task: "reference",
      family: "browser",
      split: "regression",
      severity: "critical",
      tags: ["ordinal"],
      input: { query: "اول و سوم" },
      expected: { ids: [1, 3] },
      review_status: "needs_human_review",
      rubric: {
        method: "deterministic",
        version: "browser-fixture",
        criteria: [
          {
            id: "exact_references",
            expected: true,
            description: "ارجاع‌ها دقیقاً برابر مرجع باشند.",
          },
        ],
      },
      reference: { expected_output: { ids: [1, 3] } },
    },
  ],
  results: [
    {
      case_id: "browser_reference",
      trial: 1,
      status: "pass",
      elapsed_ms: 100,
      checks: { exact_references: true },
      actual: { ids: [1, 3] },
      usage: { calls: 0 },
      reason: null,
    },
  ],
  reviews: [],
  comparison: {
    comparable: true,
    reasons: [],
    baseline_score: 80,
    current_score: 100,
    metric_deltas: { quality_score: 20, target_p95_ms: -15, calls: -2 },
    improved: ["browser_reference"],
    regressed: [],
  },
};
const suite = {
  version: "browser-fixture",
  hash: report.suite_hash,
  total: 2,
  task_counts: { reference: 1, intent: 1 },
  current: { code_hash: report.code_hash, model: "fixture-model" },
  profiles: {
    contract: {
      smoke: { cases: 1, maximum_calls: 0 },
      regression: { cases: 1, maximum_calls: 0 },
    },
    live: {
      smoke: { cases: 7, maximum_calls: 8 },
      regression: { cases: 7, maximum_calls: 8 },
    },
  },
};

test("admin evals load without paid work, send explicit cap/CSRF, support stop and human review", async ({
  page,
}) => {
  const requests: unknown[] = [];
  let running = false;
  let created = false;
  const newId = "00000000-0000-4000-8000-000000000010";
  let reviewed = false;
  await page.route("**/api/admin/**", async (route) => {
    const path = new URL(route.request().url()).pathname.replace(
      "/api/admin",
      "",
    );
    const method = route.request().method();
    if (path === "/session")
      return route.fulfill({
        json: {
          username: "browser-fixture",
          csrf_token: "browser-csrf",
          expires_at: "2099-01-01",
        },
      });
    if (path === "/evaluations/suite") return route.fulfill({ json: suite });
    if (path === "/evaluations/runs" && method === "POST") {
      expect(route.request().headers()["x-csrf-token"]).toBe("browser-csrf");
      requests.push(route.request().postDataJSON());
      running = true;
      created = true;
      return route.fulfill({
        status: 202,
        json: {
          ...report,
          id: newId,
          mode: "live",
          status: "queued",
          max_calls: 3,
        },
      });
    }
    if (path.endsWith("/cancel")) {
      expect(route.request().headers()["x-csrf-token"]).toBe("browser-csrf");
      running = false;
      return route.fulfill({ status: 204 });
    }
    if (path.includes("/reviews/")) {
      expect(route.request().headers()["x-csrf-token"]).toBe("browser-csrf");
      expect(route.request().postDataJSON().note).toBe("بازبینی آزمایشی رابط");
      reviewed = true;
      return route.fulfill({ status: 204 });
    }
    const current = running
      ? {
          ...report,
          id: newId,
          status: "running",
          mode: "live",
          completed: 0,
          total: 7,
          max_calls: 3,
        }
      : { ...report, id: created ? newId : id };
    if (path === "/evaluations/runs")
      return route.fulfill({
        json: { items: [current], total: 1, active_id: running ? newId : null },
      });
    if (
      [`/evaluations/runs/${id}`, `/evaluations/runs/${newId}`].includes(path)
    )
      return route.fulfill({ json: current });
    throw new Error(`Unexpected admin request: ${method} ${path}`);
  });
  await page.goto("/admin?section=evals");
  await expect(
    page.getByRole("heading", { name: "هر نسخه، با شواهد قابل مقایسه" }),
  ).toBeVisible();
  await expect(page.locator(".eval-case")).toHaveCount(1);
  expect(requests).toHaveLength(0);
  await expect(page.getByLabel("امتیاز اصلی ارزیابی")).toContainText(
    "100 / 100",
  );
  await expect(page.locator(".eval-comparison")).toContainText("-15 ms");
  await expect(page.locator(".eval-comparison")).toContainText("20");
  await page
    .getByText("ارجاع اول و سوم · نمونهٔ آزمایشی مرورگر", { exact: true })
    .click();
  await page
    .getByText("بازبینی انسانی · جدا از نمرهٔ خودکار", { exact: true })
    .click();
  await page.getByLabel("توضیح", { exact: true }).fill("بازبینی آزمایشی رابط");
  await page.getByRole("button", { name: "ثبت بازبینی", exact: true }).click();
  await expect(
    page.getByText("بازبینی ثبت شد.", { exact: true }),
  ).toBeVisible();
  expect(reviewed).toBe(true);
  await page
    .getByRole("combobox", { name: "نوع ارزیابی", exact: true })
    .selectOption("live");
  await page
    .getByRole("spinbutton", { name: "سقف فراخوانی", exact: true })
    .fill("3");
  await expect(
    page.getByText("سقف انتخاب‌شده کمتر از نیاز مجموعه است؛", { exact: false }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "اجرای مدل واقعی", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "توقف", exact: true }),
  ).toBeVisible();
  expect(requests).toEqual([
    {
      mode: "live",
      profile: "regression",
      target: "all",
      baseline_id: null,
      repetitions: 1,
      max_calls: 3,
    },
  ]);
  await page.getByRole("button", { name: "توقف", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "توقف", exact: true }),
  ).toHaveCount(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page
    .getByRole("heading", { name: "هر نسخه، با شواهد قابل مقایسه" })
    .scrollIntoViewIfNeeded();
  await page.screenshot({
    path: `../.local/evals/admin-browser-fixture-${test.info().project.name}.png`,
    fullPage: false,
  });
});

test("focused retest score and cost never pretend to be a full-suite result", async ({
  page,
}) => {
  const focused = {
    ...report,
    provenance: { ...report.provenance, case_ids: ["browser_reference"] },
  };
  await page.route("**/api/admin/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/session"))
      return route.fulfill({
        json: {
          username: "browser-fixture",
          csrf_token: "browser-csrf",
          expires_at: "2099-01-01",
        },
      });
    if (path.endsWith("/suite")) return route.fulfill({ json: suite });
    if (path.endsWith("/runs"))
      return route.fulfill({
        json: { items: [focused], total: 1, active_id: null },
      });
    return route.fulfill({ json: focused });
  });
  await page.goto("/admin?section=evals");
  await expect(page.getByLabel("امتیاز اصلی ارزیابی")).toContainText(
    "100 / 100",
  );
  await expect(
    page.getByText("این عدد، نتیجهٔ کل مجموعه نیست", { exact: false }),
  ).toBeVisible();
  await expect(
    page.locator(".eval-metric").filter({ hasText: "هزینهٔ تخمینی API" }),
  ).toContainText("0 USD");
  await expect(page.locator(".eval-runs")).toContainText("بازآزمایی 1 نمونه");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

// A high aggregate score must not conceal a failed request or certify a subset.
for (const includeFullFailure of [false, true])
  test(`language-family gate preserves full-run verdict (${includeFullFailure})`, async ({
    page,
  }) => {
    const modern = {
      ...report,
      mode: "live",
      profile: "all",
      provenance: {
        ...report.provenance,
        target: "all",
        case_ids: ["browser_reference"],
      },
      summary: {
        ...report.summary,
        score_version: "task-family-exact-v3",
        quality_score: 99.67,
        selected_cases: 1,
        gate: "fail",
        target_errors: ["browser_reference"],
        gate_reasons: ["target_error", "family_below_threshold"],
        family_scores: {
          "intent/inverse_weight": { selected: 3, passed: 2, score: 66.67 },
        },
      },
    };
    await page.route("**/api/admin/**", async (route) => {
      const path = new URL(route.request().url()).pathname;
      if (path.endsWith("/session"))
        return route.fulfill({
          json: {
            username: "fixture",
            csrf_token: "fixture",
            expires_at: "2099-01-01",
          },
        });
      if (path.endsWith("/suite"))
        return route.fulfill({
          json: {
            ...suite,
            profiles: {
              ...suite.profiles,
              live: {
                ...suite.profiles.live,
                all: { cases: 110, maximum_calls: 119 },
              },
            },
          },
        });
      if (path.endsWith("/runs"))
        return route.fulfill({
          json: {
            items: includeFullFailure
              ? [
                  modern,
                  {
                    ...modern,
                    id: "full-fixture",
                    provenance: { ...modern.provenance, case_ids: null },
                    summary: { ...modern.summary, selected_cases: 110 },
                  },
                ]
              : [modern],
            total: includeFullFailure ? 2 : 1,
            active_id: null,
          },
        });
      if (path.endsWith(`/runs/${id}`)) return route.fulfill({ json: modern });
      throw new Error(`Unexpected request: ${path}`);
    });
    await page.goto("/admin?section=evals");
    await expect(
      page.getByText("حداقل یک درخواست با خطای پردازش مواجه شده است.", {
        exact: true,
      }),
    ).toBeVisible();
    await expect(page.locator(".eval-version[role=status]")).toContainText(
      includeFullFailure
        ? "اجرای کامل نسخهٔ فعلی گیت را نگذرانده است"
        : "ارزیابی کاملِ مدل واقعی برای نسخهٔ فعلی ثبت نشده است",
    );
    await page
      .getByText("نتیجهٔ خانواده‌های معنایی؛ ضعیف‌ترین‌ها اول", { exact: true })
      .click();
    await expect(page.getByLabel("امتیاز خانواده‌های معنایی")).toContainText(
      "66.7 / 100",
    );
    await page.screenshot({
      path: `../.local/evals/language-20261202/panel-${test.info().project.name}.png`,
      fullPage: true,
    });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  });
