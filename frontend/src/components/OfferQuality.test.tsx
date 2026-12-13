import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { OfferQuality } from "./OfferQuality";
import type { Offer } from "../lib/types";

const offer: Offer = {
  key: "a".repeat(64),
  variant_key: null,
  retailer: "فروشگاه",
  price: 2000000,
  currency: "IRT",
  country: "IR",
  url: "https://redkicks.ir/product/example/",
  snapshot: null,
  source: "ShoeStoreLinks",
  colorway: null,
  market: "iran",
};
afterEach(() => vi.unstubAllGlobals());

it("keeps seller statement separate from certification and replica reference measurements", async () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(
    <OfferQuality
      slug="shoe"
      offer={{
        ...offer,
        quality: {
          category: "high_copy",
          basis: "seller_product_statement",
          country: "VN",
          evidence: ["کیفیت: های کپی ویتنام"],
          source_url: offer.url,
          captured_at: "2026-12-01T10:00:00Z",
          stale: true,
          disclaimer: "تأیید مستقل اصالت نیست.",
        },
      }}
    />,
  );
  expect(screen.getByText("کیفیت: های‌کپی")).toBeVisible();
  expect(screen.getByText(/کشورِ ذکرشده: ویتنام/)).toBeVisible();
  await userEvent.click(screen.getByText("متن و منبع ادعای فروشنده"));
  expect(screen.getByText(/مدل مرجع اصلی/)).toBeVisible();
  expect(screen.getByRole("button", { name: /مشاهدهٔ تحلیل قیمت/ })).toBeVisible();
  expect(fetch).not.toHaveBeenCalled();
});

it("only requests one price hypothesis on click and visibly allows unknown", async () => {
  const fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({
      status: "estimated",
      category: "unknown",
      message: "نه تأیید اصالت",
      inputs: {},
      model: "fake",
    }),
  });
  vi.stubGlobal("fetch", fetch);
  render(<OfferQuality slug="shoe" offer={offer} />);
  expect(fetch).not.toHaveBeenCalled();
  expect(screen.queryByText(/کشورِ ذکرشده/)).toBeNull(); // IR is seller market, never manufacture.
  await userEvent.click(screen.getByRole("button", { name: /مشاهدهٔ تحلیل قیمت/ }));
  expect(await screen.findByText("اصالت از قیمت: نامشخص")).toBeVisible();
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(fetch.mock.calls[0][0]).toContain(
    `/offers/${offer.key}/quality-estimate`,
  );
  expect(screen.queryByRole("button")).toBeNull();
});

it("shows a price discrepancy beside a seller declaration without inventing quality or calling AI", () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(
    <OfferQuality
      slug="shoe"
      offer={{
        ...offer,
        quality: {
          category: "original",
          basis: "seller_product_statement",
          country: null,
          evidence: ["کیفیت: اصل"],
          stale: false,
          disclaimer: "گفتهٔ فروشنده است.",
          source_url: null,
          captured_at: null,
        },
        price_comparison: {
          status: "available",
          retailers: 3,
          listing_price_toman: 2000000,
          reference_median_toman: 11000000,
          ratio: 0.1818,
          signal: "far_below_reference",
          message:
            "قیمت پایین‌تر است؛ مستر و های‌کپی از قیمت قابل تفکیک نیستند.",
        },
      }}
    />,
  );
  expect(screen.getByText("کیفیت: اصل", { selector: "strong" })).toBeVisible();
  expect(screen.getByLabelText("مقایسهٔ آماری قیمت")).toHaveTextContent(
    "11,000,000",
  );
  expect(screen.getByText(/قابل تفکیک نیستند/)).toBeVisible();
  expect(fetch).not.toHaveBeenCalled();
  expect(screen.queryByText(/کشورِ ذکرشده/)).toBeNull();
});

it("shows dated source prices separately from the seller claim and unknown size/color match", async () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(
    <OfferQuality
      slug="shoe"
      offer={{
        ...offer,
        price_comparison: {
          status: "available",
          retailers: 3,
          listing_price_toman: 2000000,
          reference_median_toman: 11000000,
          ratio: 0.1818,
          signal: "far_below_reference",
          message: "قیمت پایین‌تر است؛ اصالت قابل تأیید نیست.",
          comparison_scope: "model_level_size_color_unverified",
          references: [
            {
              retailer: "فروشگاه خارجی آزمایشی",
              store_group: "example.test",
              source_url: "https://example.test/product",
              currency: "USD",
              price_amount: "110",
              price_toman: 11000000,
              checked_at: "2026-12-07T10:00:00Z",
              expires_at: "2026-12-08T10:00:00Z",
            },
          ],
        },
      }}
    />,
  );
  expect(screen.getByText(/یکسان‌بودن دقیق سایز و رنگ/)).toBeVisible();
  await userEvent.click(screen.getByText("قیمت‌ها و فروشگاه‌های مبنای مقایسه"));
  expect(
    screen.getByRole("link", { name: "فروشگاه خارجی آزمایشی" }),
  ).toHaveAttribute("href", "https://example.test/product");
  expect(screen.getByText("110 USD")).toBeVisible();
  expect(screen.getByText("2026-12-07T10:00:00.000Z")).toBeVisible();
  expect(fetch).not.toHaveBeenCalled();
});

it("exposes three separate evidence sections and never implies an unrun AI review", () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(<OfferQuality slug="shoe" offer={offer} />);
  expect(
    screen.getByRole("region", { name: "گفتهٔ فروشنده" }),
  ).toHaveTextContent("نامشخص");
  expect(screen.getByRole("region", { name: "تحلیل قیمت" })).toHaveTextContent(
    "نامشخص",
  );
  expect(
    screen.getByRole("region", { name: "تحلیل آماری قیمت" }),
  ).toHaveTextContent("تحلیل قیمت");
  expect(screen.getByText(/اصالت مستقل:/)).toHaveTextContent("نامشخص");
  expect(fetch).not.toHaveBeenCalled();
});
