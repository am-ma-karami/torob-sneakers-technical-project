import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { FeaturedShowcase } from "./FeaturedShowcase";
import type { FeaturedShoe } from "../lib/types";

vi.mock("./shoe-studio/OrbitStage", () => ({
  OrbitStage: ({ name }: { name: string }) => <canvas aria-label={name} />,
}));

const shoes = [40586, 41349, 40830].map((shoe_id, index) => ({
  shoe_id,
  name: "Model " + index,
  slug: "model-" + index,
})) as FeaturedShoe[];

function mount() {
  vi.useFakeTimers();
  return render(
    <MemoryRouter>
      <FeaturedShowcase shoes={shoes} failed={false} retry={vi.fn()} />
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const tick = (ms: number) => act(() => vi.advanceTimersByTime(ms));
const heading = () => screen.getByRole("heading").textContent;

it("cycles every 2.5 seconds, wrapping without remounting the canvas", () => {
  const { container } = mount();
  const canvas = container.querySelector("canvas");
  expect(canvas).toBeTruthy();
  tick(2499);
  expect(heading()).toBe("Model 0");
  tick(1);
  expect(heading()).toBe("Model 1");
  expect(container.querySelector("canvas")).toBe(canvas);
  tick(2500);
  expect(heading()).toBe("Model 2");
  tick(2500);
  expect(heading()).toBe("Model 0");
});

it("keeps a manually selected model until playback resumes", () => {
  mount();
  fireEvent.click(screen.getByLabelText("کفش منتخب بعدی"));
  tick(2500);
  expect(heading()).toBe("Model 1");
  fireEvent.click(screen.getByLabelText("پخش خودکار کفش‌ها"));
  tick(2500);
  expect(heading()).toBe("Model 2");
  fireEvent.click(screen.getByLabelText("توقف پخش خودکار کفش‌ها"));
  tick(2500);
  expect(heading()).toBe("Model 2");
});

it("respects reduced motion while leaving navigation enabled", () => {
  const media = window.matchMedia("test");
  vi.spyOn(window, "matchMedia").mockReturnValue({ ...media, matches: true });
  const {container} = mount();
  tick(2500);
  expect(heading()).toBe("Model 0");
  fireEvent.click(screen.getByLabelText("کفش منتخب قبلی"));
  expect(heading()).toBe("Model 2");
  expect(container.querySelectorAll(".home-shoe-poster")).toHaveLength(1);
  expect(container.querySelector(".home-shoe-poster")).toHaveAttribute("alt", "Model 2");
});


it("keeps the public demo on the single sample and never mounts a photographic model", () => {
  vi.stubEnv("VITE_PUBLIC_DEMO", "true");
  const {container}=mount();
  expect(container.querySelector("canvas")).toBeNull();
  expect([...container.querySelectorAll("img")].every(img => img.getAttribute("src")==="/demo/shoe.webp")).toBe(true);
  expect(screen.getByText("تصویر نمونهٔ مشترک؛ عکس این مدل نیست")).toBeInTheDocument();
});
