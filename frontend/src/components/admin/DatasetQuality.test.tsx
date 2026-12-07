import { render, screen, within, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { Admin } from "../../pages/Admin";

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
      retailer_id: "example",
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
function show(fetcher: ReturnType<typeof vi.fn>) {
  vi.stubGlobal("fetch", fetcher);
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter initialEntries={["/admin?section=dataset"]}>
        <Admin />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
afterEach(() => vi.unstubAllGlobals());
const identity = {
  username: "synthetic",
  csrf_token: "synthetic",
  expires_at: "2027-01-01",
};
const ok = (data: unknown) => ({
  ok: true,
  status: 200,
  json: async () => data,
});
it("separates model link coverage from fresh buying evidence and refreshes without paid actions", async () => {
  const fetcher = vi.fn(async (url: string) => {
    if (url.endsWith("/session")) return ok(identity);
    expect(url).toBe("/api/admin/dataset");
    return ok(report);
  });
  show(fetcher);
  await screen.findByRole("heading", { name: "کیفیت منابع ایرانی" });
  const stats = await screen.findByLabelText("پوشش مدل‌ها");
  expect(
    within(stats).getByText("مدل دارای لینک ایرانی").parentElement,
  ).toHaveTextContent("3");
  expect(
    within(stats).getByText("مدل با مشاهدهٔ معتبر خرید").parentElement,
  ).toHaveTextContent("1");
  expect(screen.getByText(/این عدد تأیید لحظه‌ای/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "کیفیت داده‌ها" })).toHaveAttribute(
    "aria-current",
    "page",
  );
  expect(screen.getByRole("link", { name: "Synthetic shoe" })).toHaveAttribute(
    "href",
    "/shoes/synthetic-shoe#stores",
  );
  await userEvent.click(
    screen.getByRole("button", { name: "به‌روزرسانی گزارش" }),
  );
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(3));
  for (const call of fetcher.mock.calls)
    expect((call as unknown[])[1]).not.toMatchObject({ method: "POST" });
});
it("shows a recoverable error rather than zero coverage on a failed report", async () => {
  show(
    vi.fn(async (url: string) =>
      url.endsWith("/session")
        ? ok(identity)
        : {
            ok: false,
            status: 503,
            json: async () => ({
              error: { message: "داده‌ها فعلاً در دسترس نیستند" },
            }),
          },
    ),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "داده‌ها فعلاً در دسترس نیستند",
  );
  expect(screen.queryByLabelText("پوشش مدل‌ها")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "تلاش دوباره" })).toBeVisible();
});
