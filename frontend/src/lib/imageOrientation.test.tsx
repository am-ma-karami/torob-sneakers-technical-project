import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProductImage } from "../components/Shared";
import { mirrorShoeImage } from "./imageOrientation";

// Independently inspected opposite-facing photographs of the SAME model.
const right = "/media/studio/adidas-adizero-evo-sl/lateral.webp";
const left = "/media/studio/adidas-adizero-evo-sl/medial.webp";

describe("reviewed shoe photo orientation", () => {
  it("mirrors only the reviewed right-facing view, preserving its exact source", () => {
    const { rerender } = render(
      <ProductImage src={right} name="adidas Adizero EVO SL" />,
    );
    expect(screen.getByRole("img")).toHaveAttribute(
      "data-shoe-mirrored",
      "true",
    );
    expect(screen.getByRole("img")).toHaveAttribute("src", right);
    rerender(<ProductImage src={left} name="adidas Adizero EVO SL" />);
    expect(screen.getByRole("img")).toHaveAttribute(
      "data-shoe-mirrored",
      "false",
    );
    expect(screen.getByRole("img")).toHaveAttribute("src", left);
  });
  it("does not infer a flip from a model name, host, filename substring or unknown URL", () => {
    for (const src of [
      null,
      "",
      right + "?unreviewed-version=2",
      "https://example.com" + right,
      "/media/brands/adidas.svg",
    ])
      expect(mirrorShoeImage(src)).toBe(false);
  });
  it("leaves diagrams, labels and missing-image fallback content readable", () => {
    const chart =
      "https://cdn.runrepeat.com/storage/gallery/product_content/40586/adidas-adizero-evo-sl-shock-absorption-heel-23147094-720.jpg";
    const { rerender } = render(<ProductImage src={chart} name="جذب ضربه" />);
    expect(screen.getByRole("img")).toHaveAttribute(
      "data-shoe-mirrored",
      "false",
    );
    rerender(<ProductImage src={right} name="کفش" />);
    fireEvent.error(screen.getByRole("img"));
    expect(screen.getByText("تصویر در دسترس نیست")).toBeVisible();
    expect(screen.getByRole("img")).not.toHaveAttribute("data-shoe-mirrored");
  });
});
