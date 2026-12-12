import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it } from "vitest";
import { ShoeCard } from "./ShoeCard";
import { ComparisonProvider } from "../lib/comparison";
import { summaries } from "../test/fixtures";

it("uses one product link above the divider and only quality evidence below", () => {
  const shoe = summaries[0];
  const { container } = render(
    <MemoryRouter>
      <ComparisonProvider>
        <ShoeCard
          shoe={{
            ...shoe,
            shopping_evidence: {
              minimum_toman: "2000000",
              observed_at: null,
              eligible_snapshots: 1,
              registered_links: 1,
            },
          }}
        />
      </ComparisonProvider>
    </MemoryRouter>,
  );
  const links = screen.getAllByRole("link");
  expect(links).toHaveLength(2);
  const primary = screen.getByRole("link", { name: `بررسی ${shoe.name}` });
  expect(primary).toContainElement(
    container.querySelector(".card-measurements"),
  );
  expect(primary).toContainElement(container.querySelector("img"));
  expect(primary).toHaveAttribute("href", `/shoes/${shoe.slug}`);
  expect(primary.querySelector("button, a")).toBeNull();
  const lower = container.querySelector(".card-secondary") as HTMLElement;
  expect(within(lower).getAllByRole("link")).toHaveLength(1);
  expect(
    within(lower).getByRole("link", { name: "شواهد کیفیت" }),
  ).toHaveAttribute("href", `/shoes/${shoe.slug}/evidence`);
  fireEvent.click(
    screen.getByRole("button", { name: `افزودن ${shoe.name} به مقایسه` }),
  );
  expect(
    screen.getByRole("button", { name: `حذف ${shoe.name} از مقایسه` }),
  ).toHaveAttribute("aria-pressed", "true");
});
