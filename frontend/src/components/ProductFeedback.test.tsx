import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { ProductFeedback } from "./ProductFeedback";
afterEach(() => vi.unstubAllGlobals());
it("does not claim feedback was saved when privacy settings exclude it", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({ ok: true, json: async () => ({ recorded: false }) })),
  );
  render(<ProductFeedback />);
  await userEvent.click(screen.getByRole("button", { name: "بله" }));
  expect(await screen.findByRole("status")).toHaveTextContent("ثبت نشد");
  expect(screen.queryByText("بازخوردت ثبت شد؛ ممنون.")).not.toBeInTheDocument();
});
it("sends an exact listing report and never sends inventory updates", async () => {
  const fetcher = vi.fn(async () => ({
    ok: true,
    json: async () => ({ recorded: true }),
  }));
  vi.stubGlobal("fetch", fetcher);
  render(<ProductFeedback shoeId={40586} offerKey={"a".repeat(64)} />);
  await userEvent.click(screen.getByText("گزارش مشکل این پیشنهاد"));
  await userEvent.click(screen.getByRole("button", { name: "ثبت گزارش" }));
  expect(await screen.findByRole("status")).toHaveTextContent(
    "بازخوردت ثبت شد",
  );
  expect(
    JSON.parse(
      (fetcher.mock.calls[0] as unknown as [string, RequestInit])[1]
        .body as string,
    ),
  ).toEqual({
    category: "price_wrong",
    shoe_id: 40586,
    offer_key: "a".repeat(64),
  });
});
