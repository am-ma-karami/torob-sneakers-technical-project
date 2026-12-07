import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { expect, it } from "vitest";
import { EvalDatasetCard } from "./EvalDatasetCard";
import { DatasetHealth } from "./DatasetHealth";

it("exposes declared input and expected output separately from a model accuracy claim", async () => {
  render(
    <EvalDatasetCard
      audit={{
        cases: 10,
        families: 4,
        normalized_outcome_cases: 2,
        rubric_criteria: 30,
        independent_human_reviewed: 0,
        human_review_pending: 10,
        tasks: [],
        examples: [
          {
            id: "synthetic",
            title: "نمونهٔ کنترل",
            input: { q: "کفش ارزان" },
            expected: { hard: {}, unsupported: false },
            criteria: ["normalized_intent"],
          },
        ],
      }}
    />,
  );
  expect(screen.getByText(/کالیبراسیون انسانی/)).toBeVisible();
  await userEvent.click(
    screen.getByText("نمونهٔ ورودی، خروجی مورد انتظار و معیارها"),
  );
  await userEvent.click(screen.getByText("نمونهٔ کنترل"));
  expect(screen.getByText(/"unsupported": false/)).toBeVisible();
});

it("keeps missing and invalid measurements distinct and offers a source refresh queue", async () => {
  render(
    <MemoryRouter>
      <DatasetHealth
        data={{
          models: 4,
          measurements: [
            {
              key: "weight_g",
              label: "وزن",
              unit: "g",
              valid: 2,
              invalid: 1,
              missing: 1,
            },
          ],
          categories: [],
          research_queue_total: 1,
          research_queue: [
            {
              id: 1,
              name: "Synthetic shoe",
              slug: "synthetic-shoe",
              action: "refresh_domestic_snapshot",
            },
          ],
        }}
      />
    </MemoryRouter>,
  );
  expect(screen.getByRole("columnheader", { name: "ثبت نشده" })).toBeVisible();
  await userEvent.click(screen.getByText(/اقدام بعدی برای تکمیل منابع/));
  expect(screen.getByRole("link", { name: "Synthetic shoe" })).toHaveAttribute(
    "href",
    "/shoes/synthetic-shoe#stores",
  );
  expect(screen.getByText(/بررسی دوبارهٔ فروشگاه فعلی/)).toBeVisible();
});
