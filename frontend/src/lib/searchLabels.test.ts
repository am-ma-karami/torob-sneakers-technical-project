import { describe, expect, it } from "vitest";
import { display, displayUnsupported } from "./searchLabels";

describe("advisor requirement labels", () => {
  it("displays every canonical activity in Persian", () => {
    const categories = [
      "running-shoes",
      "walking-shoes",
      "hiking-shoes",
      "hiking-boots",
      "hiking-sandals",
      "training-shoes",
      "basketball-shoes",
      "tennis-shoes",
      "track-spikes",
      "cross-country-shoes",
      "sneakers",
    ];
    for (const category of categories)
      expect(display(category)).toMatch(/[آ-ی]/);
    expect(display(["hiking-shoes", "hiking-boots"])).toBe(
      "طبیعت‌گردی، بوت کوهنوردی",
    );
  });
  it("translates known saved price phrases without hiding mixed requirements", () => {
    expect(displayUnsupported("A low price")).toBe("قیمت پایین");
    expect(displayUnsupported("low cost.")).toBe("قیمت پایین");
    expect(displayUnsupported("low price and pain relief")).toBe(
      "low price and pain relief",
    );
    expect(displayUnsupported("قیمت کمتر از ۵ میلیون تومان")).toBe(
      "قیمت کمتر از ۵ میلیون تومان",
    );
  });
});
