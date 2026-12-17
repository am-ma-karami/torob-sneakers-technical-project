import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";

// Only public, manually authored gold. These fixtures never assert model accuracy.
const baseline = JSON.parse(
  readFileSync(
    "../backend/app/content/observability/contracts-v1.json",
    "utf8",
  ),
);
const extension = JSON.parse(
  readFileSync(
    "../backend/app/content/observability/contracts-v2.json",
    "utf8",
  ),
);
const suite = { ...extension, cases: [...baseline.cases, ...extension.cases] };
const ratio = { value: null, numerator: 0, denominator: 0 };
const defs = [
  {
    key: "availability",
    title: "دسترس‌پذیری فنی",
    formula: "موفق ÷ معتبر",
    unit: "%",
    target: 99,
    direction: "gte",
    minimum: 30,
    note: "این معیار دقت پیشنهاد نیست.",
  },
  {
    key: "fallback_rate",
    title: "پاسخ جایگزین",
    formula: "fallback ÷ پاسخ RAG",
    unit: "%",
    target: 5,
    direction: "lte",
    minimum: 30,
    note: "از دست نرفتن داده‌های معتبر",
  },
  {
    key: "intent_acceptance",
    title: "پذیرش برداشت نیاز",
    formula: "عبور ÷ تلاش اعتبارسنجی",
    unit: "%",
    target: 99,
    direction: "gte",
    minimum: 30,
    note: "پذیرش، دقت زبان طبیعی نیست.",
  },
];
const traceId = "a".repeat(32);
const trace = {
  id: traceId,
  parent_trace_id: null,
  operation: "advisor",
  route: "/api/advisor/turn",
  http_status: 200,
  outcome: "review",
  elapsed_ms: 100,
  source: "demo",
  started_at: "2026-12-04T10:00:00Z",
  root_span_id: "b".repeat(16),
  provenance: {
    code_hash: "c".repeat(64),
    model: "fixture",
    prompt_hash: "d".repeat(64),
    commit: "fixture",
  },
  spans: [
    {
      span_id: "c".repeat(16),
      parent_span_id: "b".repeat(16),
      name: "graph_interpret",
      status: "ok",
      offset_ms: 0,
      elapsed_ms: 90,
      error_category: null,
    },
    {
      span_id: "d".repeat(16),
      parent_span_id: "c".repeat(16),
      name: "intent_validation",
      status: "error",
      offset_ms: 3,
      elapsed_ms: 3,
      error_category: "INVALID_EVIDENCE",
    },
  ],
  records: [{ event: "ai_outcome", phase: "review" }],
};
const summary = {
  request_count: 0,
  trace_count: 0,
  provider_admissions: 0,
  requests_per_second: 0,
  availability: ratio,
  rejected: ratio,
  retrieval_yield: ratio,
  grounding_acceptance: ratio,
  fallback_rate: ratio,
  capacity_rejection: ratio,
  trace_health: ratio,
  token_coverage: ratio,
  provider_success: ratio,
  intent_acceptance: ratio,
  graph_steps: { n: 0, mean: null, p95: null },
  input_tokens: 0,
  output_tokens: 0,
  outcome_counts: {},
  latency: {
    advisor: {
      n: 0,
      p50_ms: null,
      p95_ms: null,
      assessment: "insufficient_sample",
    },
  },
};
const emptyAlerts = {
  overall: "insufficient_data",
  active_count: 0,
  uncertain_count: 12,
  checks: {},
  delivery: "in_panel_only_no_external_notifications",
};
const data = {
  version_scope: "current",
  alerts: emptyAlerts,
  items: [],
  total: 0,
  offset: 0,
  page_size: 20,
  hours: 24,
  summary,
  population_complete: true,
  definitions: defs,
  quality: { live: null, contract: null },
  policy: {
    enabled: true,
    minimum_samples: 30,
    latency_p95_ms: 10000,
    retention_days: 7,
  },
  persistence: { attempted: 0, stored: 0, failed: 0 },
  cost: { amount: 0, currency: "USD", status: "no_provider_calls" },
  current: trace.provenance,
  latest_check: null,
};

test("observability separates missing data, demo and handwritten gold; zero paid calls", async ({
  page,
}, testInfo) => {
  const writes: string[] = [];
  const run = {
    id: "fixture-run",
    created_at: "2026-12-04T10:00:00Z",
    current: true,
    suite_hash: "s".repeat(64),
    code_hash: "c".repeat(64),
    snapshot: suite,
    summary: {
      passed: 67,
      total: 67,
      score: 100,
      gate: "pass",
      calls: 0,
      scope: "telemetry_contracts_not_model_accuracy",
    },
    results: suite.cases.map((c: { id: string }) => ({
      id: c.id,
      passed: true,
      checks: {},
      actual: {},
    })),
  };
  await page.route("**/api/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/api/admin/session")
      return route.fulfill({
        json: {
          username: "test-observer",
          csrf_token: "fixture-csrf",
          expires_at: "2099-01-01",
        },
      });
    if (path === "/api/admin/observability/contracts")
      return route.fulfill({ json: { suite, latest: null } });
    if (path === "/api/admin/observability/evaluations") {
      if (route.request().method() === "POST") {
        expect(route.request().headers()["x-csrf-token"]).toBe("fixture-csrf");
        writes.push(path);
        return route.fulfill({ json: run });
      }
      return route.fulfill({ json: { items: [] } });
    }
    if (path === "/api/admin/observability/demo")
      return route.fulfill({
        json: {
          ...data,
          items: [trace],
          demo_traces: [trace],
          total: 1,
          demo: true,
          summary: {
            ...summary,
            request_count: 1,
            trace_count: 1,
            availability: { value: 100, numerator: 1, denominator: 1 },
          },
        },
      });
    if (path === "/api/admin/observability")
      return route.fulfill({ json: data });
    // Unknown API calls never escape to live inference or visitor writes.
    return route.fulfill({ status: 404, json: {} });
  });
  await page.goto("/admin?section=observability");
  await expect(
    page.getByRole("heading", { name: "از درخواست تا تصمیم مشاور" }),
  ).toBeVisible();
  await expect(page.getByText("برای این نسخه تأیید نشده")).toHaveCount(2);
  const availability = page
    .locator(".obs-kpi")
    .filter({ hasText: "دسترس‌پذیری فنی" });
  await expect(availability.locator("strong")).toHaveText("—");
  await expect(
    availability.getByText("بدون داده", { exact: true }),
  ).toBeVisible();
  await availability.getByText("تعریف و معیار").click();
  await expect(availability.getByText("موفق ÷ معتبر")).toBeVisible();
  await page.getByRole("button", { name: "پیش‌نمایش با دادهٔ نمایشی" }).click();
  await expect(page.locator(".obs-notice[role=status]")).toContainText("دادهٔ نمایشی و ساختگی");
  await expect(availability.getByText("نمونه ناکافی برای قضاوت")).toBeVisible();
  await page
    .getByRole("button", { name: `جزئیات مسیر ${traceId.slice(0, 12)}` })
    .click();
  await expect(page.locator(".obs-waterfall")).toContainText("graph_interpret");
  await expect(page.locator(".obs-waterfall")).toContainText(
    "INVALID_EVIDENCE",
  );
  const first = page.locator(".obs-gold-case").first();
  await first.locator("summary").first().click();
  await expect(
    first.getByRole("heading", { name: "خروجی مورد انتظار · دستی" }),
  ).toBeVisible();
  await expect(first.locator("pre").nth(1)).toContainText("availability.value");
  await page.getByRole("button", { name: "اجرای قراردادهای معیارها" }).click();
  await expect(page.locator(".obs-contract-score")).toContainText("100");
  expect(writes).toEqual(["/api/admin/observability/evaluations"]);
  await page.getByRole("button", { name: "دادهٔ واقعی", exact: true }).click();
  await expect(availability.locator("strong")).toHaveText("—");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: testInfo.outputPath("observability.png"),
    fullPage: true,
  });
});

test("current-version isolation, evidence-linked warnings and cancelled-span labels", async ({
  page,
}) => {
  const scopes: string[] = [];
  const breach = {
    key: "availability",
    title: "دسترس‌پذیری فنی",
    status: "breach",
    minimum: 30,
    numerator: 29,
    denominator: 30,
    value: 96.6667,
    threshold: 99,
    direction: "gte",
    scope: "selected_public_window",
    action: "traceهای خطای HTTP را باز کن.",
  };
  await page.route("**/api/**", (route) => {
    const url = new URL(route.request().url()),
      path = url.pathname;
    if (path === "/api/admin/session")
      return route.fulfill({
        json: {
          username: "synthetic",
          csrf_token: "synthetic",
          expires_at: "2099-01-01",
        },
      });
    if (path.endsWith("/contracts"))
      return route.fulfill({ json: { suite, latest: null } });
    if (path.endsWith("/evaluations"))
      return route.fulfill({ json: { items: [] } });
    if (path.startsWith("/api/admin/observability/traces/"))
      return route.fulfill({
        json: {
          trace: {
            ...trace,
            source: "public",
            http_status: 0,
            outcome: "cancelled",
            cancelled: true,
            spans: [
              {
                ...trace.spans[0],
                status: "cancelled",
                error_category: "CancelledError",
              },
            ],
          },
          children: [],
        },
      });
    if (path === "/api/admin/observability") {
      const scope = url.searchParams.get("version_scope") || "";
      scopes.push(scope);
      if (scope === "all")
        return route.fulfill({
          json: {
            ...data,
            version_scope: "all",
            items: [trace],
            total: 1,
            alerts: {
              ...emptyAlerts,
              overall: "attention",
              active_count: 1,
              checks: { availability: breach },
            },
            summary: {
              ...summary,
              stages: {
                llm_structured: {
                  count: 30,
                  ok: 29,
                  errors: 1,
                  cancelled: 0,
                  unfinished: 0,
                  timed: 30,
                  p50_ms: 500,
                  p95_ms: 1000,
                  error_categories: { TimeoutError: 1 },
                  example_trace_id: traceId,
                },
              },
            },
          },
        });
      return route.fulfill({ json: data });
    }
    return route.fulfill({ status: 404, json: {} });
  });
  await page.goto("/admin?section=observability");
  await expect(
    page.getByRole("heading", { name: "الان چه چیزی نیاز به بررسی دارد؟" }),
  ).toBeVisible();
  await expect(page.locator(".obs-assessment")).toContainText(
    "داده برای قضاوت کامل کافی نیست",
  );
  await page.getByLabel("نسخهٔ اجرا", { exact: true }).selectOption("all");
  await expect(page.locator(".obs-incident")).toContainText("96.667");
  await expect(page.locator(".obs-scope-note")).toContainText("آمار چند نسخه");
  await expect(page.locator(".obs-stage-table")).toContainText("TimeoutError");
  await page
    .getByRole("button", { name: "trace نمونهٔ llm_structured" })
    .click();
  await expect(page.locator(".obs-waterfall")).toContainText("لغوشده");
  await expect(page.locator(".obs-waterfall")).not.toContainText("پایان موفق");
  await page.getByLabel("نسخهٔ اجرا", { exact: true }).selectOption("current");
  await expect(page.locator(".obs-incident")).toHaveCount(0);
  await expect(page.locator(".obs-assessment")).toContainText(
    "داده برای قضاوت کامل کافی نیست",
  );
  expect([...new Set(scopes)]).toEqual(["current", "all"]); // StrictMode can cancel/repeat a read-only mount GET.
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
