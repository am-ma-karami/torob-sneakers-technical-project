import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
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

it("keeps different listing types and unknowns visible without certifying the model", async () => {
  render(<QualityEvidenceSummary summary={mixed} />);
  expect(screen.getByText("اصل")).toBeVisible();
  expect(screen.getByText("مستر کوالیتی")).toBeVisible();
  expect(screen.getAllByText("به گفتهٔ فروشنده")).toHaveLength(2);
  await userEvent.click(screen.getByText("جزئیات شواهد و محدودیت‌ها"));
  expect(screen.getByText(/1 درگاه با کیفیت نامشخص/)).toBeVisible();
  expect(screen.getByText(/ادعاهای قدیمی/)).toBeVisible();
  expect(screen.getByText(/اصالت مستقل:/)).toHaveTextContent("نامشخص");
});

it("never treats missing summary as genuine and links a card to its own stores", () => {
  render(<QualityEvidenceSummary compact href="/shoes/test#stores" />);
  expect(screen.getByText("نامشخص؛ مدرک کافی ثبت نشده")).toBeVisible();
  expect(screen.getByRole("link", { name: "شواهد هر درگاه" })).toHaveAttribute(
    "href",
    "/shoes/test#stores",
  );
});
