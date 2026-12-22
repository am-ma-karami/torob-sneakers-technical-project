import { render, screen, fireEvent } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ProductImage } from "./Shared";
import { ComparisonPhoto } from "./ComparisonPhoto";
import { galleryImages } from "../lib/gallery";
import { mirrorShoeImage } from "../lib/imageOrientation";
import { DEMO_IMAGE } from "../lib/publicDemo";
import { MemoryRouter } from "react-router-dom";
import { ShoeCard } from "./ShoeCard";
import { ComparisonProvider } from "../lib/comparison";
import { summaries } from "../test/fixtures";
import pilot from "../lib/catalogPilot.json";
import type { Shoe } from "../lib/types";

it("uses one labeled local sample without trying remote photos or fallback candidates", () => {
  vi.stubEnv("VITE_PUBLIC_DEMO", "true");
  render(<ProductImage src="https://cdn.runrepeat.com/real.jpg" fallbacks={["/other.jpg"]} name="Other model" />);
  expect(screen.getByRole("img")).toHaveAttribute("src", DEMO_IMAGE);
  expect(screen.getByRole("img")).toHaveAccessibleName(/نمونهٔ مشترک/);
  fireEvent.error(screen.getByRole("img"));
  expect(screen.getByRole("img")).toHaveAccessibleName(/در دسترس نیست/);
  expect(screen.getByRole("img").tagName).toBe("DIV");
});

it("uses the same sample on comparison and selected-color galleries without claiming an exact color", () => {
  vi.stubEnv("VITE_PUBLIC_DEMO", "true");
  render(<ComparisonPhoto shoeId={40586} variantKey="unknown" src="/real.jpg" name="Other model" />);
  expect(screen.getByRole("img")).toHaveAttribute("src", DEMO_IMAGE);
  const shoe={variants:[],summary:{image_url:null},media:{images:[]}} as unknown as Shoe;
  expect(galleryImages(shoe,"unknown")).toEqual([DEMO_IMAGE]);
});


it("does not request the removed studio photo even when a known catalog source is supplied", () => {
  vi.stubEnv("VITE_PUBLIC_DEMO", "true");
  render(<MemoryRouter><ComparisonProvider><ShoeCard catalog shoe={{...summaries[0],shoe_id:40948,catalog_image_url:pilot[40948].source}} /></ComparisonProvider></MemoryRouter>);
  expect(screen.getByRole("img")).toHaveAttribute("src", DEMO_IMAGE);
});


it("retains the sample photograph's verified original direction", () => {
  expect(mirrorShoeImage(DEMO_IMAGE)).toBe(mirrorShoeImage("/media/featured/adidas-adizero-evo-sl.webp"));
});
