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
  expect(screen.getByRole("link", { name: "شواهد کیفیت" })).toHaveAttribute(
    "href",
    "/shoes/test/evidence?offer=key",
  );
});
it("labels a reviewed foreign-source estimate without claiming a seller declaration", () => {
  render(
    <MemoryRouter>
      <OfferQualityPreview
        href="/shoes/test/evidence"
        offer={{
          ...offer,
          market: "foreign",
          source_quality: {
            category: "original",
            basis: "official_brand",
            authentication: "unverified",
            source_url: "https://www.adidas.de/en",
            listing_target: "https://www.adidas.de/product/test",
            reviewed_on: "2026-12-12",
            message: "اصل احتمالی · برآورد از فروشگاه رسمی برند",
          },
        }}
      />
    </MemoryRouter>,
  );
  expect(
    screen.getByText("اصل احتمالی · برآورد از فروشگاه رسمی برند"),
  ).toBeVisible();
  expect(screen.queryByText(/به گفتهٔ فروشنده/)).toBeNull();
});
it("does not infer authenticity for an unreviewed foreign store", () => {
  render(
    <MemoryRouter>
      <OfferQualityPreview
        href="/shoes/test/evidence"
        offer={{ ...offer, market: "foreign" }}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText("نوع کیفیت تأیید نشده")).toBeVisible();
  expect(screen.queryByText(/اصل احتمالی/)).toBeNull();
});
it("shows a price hypothesis separately without replacing a seller declaration", () => {
  const hypothesis = {
    category: "possible_replica" as const,
    basis: "observed_price_discrepancy_v1" as const,
    confidence: "uncalibrated" as const,
    authentication: "unverified" as const,
    label: "احتمال نسخهٔ غیراصل",
    message: "مستر و های‌کپی از قیمت قابل تفکیک نیستند.",
  };
  render(
    <MemoryRouter>
      <OfferQualityPreview
        href="/shoes/test/evidence"
        offer={{
          ...offer,
          quality: {
            category: "original",
            basis: "seller_product_statement",
            country: null,
            evidence: ["کیفیت: اصل"],
            source_url: offer.url,
            captured_at: null,
            stale: false,
            disclaimer: "ادعای فروشنده",
          },
          price_comparison: { ...price, quality_hypothesis: hypothesis },
        }}
      />
    </MemoryRouter>,
  );
  expect(screen.getByText("اصل · به گفتهٔ فروشنده")).toBeVisible();
  expect(
    screen.getByText("احتمال نسخهٔ غیراصل · برآورد احتمالی قیمت"),
  ).toBeVisible();
  expect(screen.getAllByRole("link")).toHaveLength(1);
});
