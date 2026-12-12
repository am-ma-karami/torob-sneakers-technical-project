import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it } from "vitest";
import { QualityEvidenceSummary } from "./QualityEvidenceSummary";
import type { QualitySummary } from "../lib/types";

const mixed: QualitySummary = {
  status: "mixed",
  scope: "iran_listings",
  authentication: "unverified",
  categories: [
    { category: "original", listings: 1 },
    { category: "master_quality", listings: 2 },
  ],
  total_listings: 4,
  unknown_listings: 1,
  stale_listings: 1,
  conflicting_listings: 0,
  disclaimer: "گفته فروشنده",
};
it("keeps seller attribution in the same short line as the declared types", () => {
  render(
    <MemoryRouter>
      <QualityEvidenceSummary summary={mixed} href="/shoes/test/evidence" />
    </MemoryRouter>,
  );
  expect(
    screen.getByText("اصل / مستر کوالیتی · به گفتهٔ فروشنده"),
  ).toBeVisible();
  expect(screen.queryByText(/اصالت مستقل|مدرک کافی|درگاه نامشخص/)).toBeNull();
  expect(screen.getByRole("link", { name: "شواهد و جزئیات" })).toHaveAttribute(
    "href",
    "/shoes/test/evidence",
  );
});
it("does not repeat generic unknown warnings when there is no evidence", () => {
  render(
    <MemoryRouter>
      <QualityEvidenceSummary compact href="/shoes/test/evidence" />
    </MemoryRouter>,
  );
  expect(screen.queryByText(/نامشخص|بررسی نشده/)).toBeNull();
  expect(screen.getByRole("link", { name: "شواهد و جزئیات" })).toHaveAttribute(
    "href",
    "/shoes/test/evidence",
  );
});
