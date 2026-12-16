import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it } from "vitest";
import { ShoeCard } from "./ShoeCard";
import { ComparisonProvider } from "../lib/comparison";
import { summaries } from "../test/fixtures";

import pilot from "../lib/catalogPilot.json";
import { mirrorShoeImage } from "../lib/imageOrientation";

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

const studioTest = it.runIf(import.meta.env.VITE_CATALOG_PILOT !== "false");
const first = {
  ...summaries[0],
  shoe_id: 40948,
  catalog_image_url: pilot[40948].source,
  image_url: "/general.jpg",
};

function showCard(shoe = first, catalog = true) {
  return render(
    <MemoryRouter>
      <ComparisonProvider>
        <ShoeCard catalog={catalog} shoe={shoe} />
      </ComparisonProvider>
    </MemoryRouter>,
  ).container;
}

studioTest(
  "limits the studio to the approved catalog identities, independent of rank",
  () => {
    expect(Object.keys(pilot).map(Number)).toEqual([
      38176, 39575, 40044, 40397, 40420, 40519, 40586, 40731, 40747, 40948,
    ]);
    for (const [id, photo] of Object.entries(pilot)) {
      const card = showCard({
        ...first,
        shoe_id: Number(id),
        catalog_image_url: photo.source,
      });
      const img = card.querySelector("img");
      expect(img).toHaveAttribute("src", photo.url);
      expect(img).toHaveAttribute("loading", "lazy");
      expect(img).toHaveAttribute(
        "data-shoe-mirrored",
        String(mirrorShoeImage(photo.source)),
      );
    }
    expect(showCard(first, false).querySelector("img")).toHaveAttribute(
      "src",
      first.catalog_image_url,
    );
    expect(
      showCard({ ...first, shoe_id: 40830 }).querySelector("img"),
    ).toHaveAttribute("src", first.catalog_image_url);
    expect(
      showCard({ ...first, catalog_image_url: "/new-color.jpg" }).querySelector(
        "img",
      ),
    ).toHaveAttribute("src", "/new-color.jpg");
  },
);

studioTest(
  "restores normal styles and the original fallback chain on derivative failure",
  () => {
    const card = showCard();
    const fail = () => fireEvent.error(card.querySelector("img")!);
    expect(card.querySelector("article")).toHaveAttribute(
      "data-catalog-studio",
    );
    fail();
    expect(card.querySelector("article")).not.toHaveAttribute(
      "data-catalog-studio",
    );
    expect(card.querySelector("img")).toHaveAttribute(
      "src",
      first.catalog_image_url,
    );
    fail();
    expect(card.querySelector("img")).toHaveAttribute("src", first.image_url);
    fail();
    expect(card.querySelector(".image-fallback")).toBeTruthy();
  },
);

it.runIf(
  import.meta.env.VITE_CATALOG_PILOT !== "false" &&
    import.meta.env.VITE_CATALOG_EXPANSION !== "false",
)(
  "uses the expanded cutout only for its catalog photo and recovers on error",
  () => {
    const shoe = {
      ...first,
      shoe_id: 16674,
      catalog_image_url:
        "https://cdn.runrepeat.com/i/adidas/16674/adidas-ultra-boost-2020-shoes-core-black-core-black-solar-red-ef73-600.jpg",
    };
    const card = showCard(shoe);
    const img = card.querySelector("img")!;
    expect(img.getAttribute("src")).toMatch(
      /^\/catalog-studio\/16674-[a-f0-9]+\.webp$/,
    );
    fireEvent.error(img);
    expect(card.querySelector("img")).toHaveAttribute(
      "src",
      shoe.catalog_image_url,
    );
    expect(showCard(shoe, false).querySelector(".studio-cutout")).toBeNull();
    expect(
      showCard({ ...shoe, catalog_image_url: "/other.jpg" }).querySelector(
        ".studio-cutout",
      ),
    ).toBeNull();
  },
);
