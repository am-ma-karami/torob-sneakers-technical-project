import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it } from "vitest";
import { OfferQualityPreview } from "./OfferQualityPreview";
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
const price: NonNullable<Offer["price_comparison"]> = {
  status: "available",
  retailers: 3,
  listing_price_toman: 2000000,
  reference_median_toman: 10000000,
  ratio: 0.2,
  signal: "far_below_reference",
  message: "قیمت کمتر است؛ اصالت قابل اثبات نیست.",
};
it("prioritizes the seller claim over an independent price signal", () => {
  render(
    <MemoryRouter>
      <OfferQualityPreview
        href="/shoes/test/evidence"
        offer={{
          ...offer,
          price_comparison: price,
          quality: {
            category: "master_quality",
            basis: "seller_product_statement",
            country: null,
            evidence: ["مستر کوالیتی"],
            source_url: offer.url,
            captured_at: null,
            stale: false,
            disclaimer: "گفته فروشنده",
          },
        }}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText("مستر کوالیتی · به گفتهٔ فروشنده")).toBeVisible();
  expect(screen.queryByText(/تحلیل قیمت/)).toBeNull();
});
it("uses available numeric price analysis when no seller category is stated", () => {
  render(
    <MemoryRouter>
      <OfferQualityPreview
        href="/shoes/test/evidence"
        offer={{ ...offer, price_comparison: price }}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText("تحلیل قیمت: بسیار پایین‌تر از مرجع")).toBeVisible();
  expect(screen.queryByText(/اصل|مستر|های‌کپی/)).toBeNull();
});
it("does not fill an unreviewed offer with repetitive warnings or invented analysis", () => {
  render(
    <MemoryRouter>
      <OfferQualityPreview
        href="/shoes/test/evidence?offer=key"
        offer={offer}
      />
    </MemoryRouter>,
  );
  expect(screen.queryByText(/نامشخص|بررسی نشده|اصالت مستقل/)).toBeNull();
  expect(screen.getByRole("link", { name: "شواهد و جزئیات" })).toHaveAttribute(
    "href",
    "/shoes/test/evidence?offer=key",
  );
});
