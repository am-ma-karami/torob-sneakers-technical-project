import { test, expect } from "@playwright/test";

test("reviewed master listings retain seller attribution and visible source prices", async ({
  page,
}) => {
  await page.goto("/shoes/nike-v2k-run");
  const stores = page.getByRole("region", { name: "قیمت و فروشگاه‌ها" });
  await stores.getByRole("button", { name: /^ایران\s/ }).click();
  const row = stores
    .locator(".store-offer")
    .filter({ hasText: "پلازا" })
    .first();
  await expect(row.getByText("مستر کوالیتی · به گفتهٔ فروشنده")).toBeVisible();
  await expect(row.locator(".store-offer-price strong")).toContainText(
    /12,095,000|12,295,000/,
  );
  await expect(row.getByText("موجود در آخرین بررسی")).toBeVisible();
  await row.getByRole("link", { name: "شواهد کیفیت" }).click();
  const evidence = page
    .locator(".store-offer")
    .filter({ hasText: "پلازا" })
    .first();
  await expect(
    evidence.getByText("کیفیت: مستر کوالیتی", { exact: true }),
  ).toBeVisible();
  await expect(evidence.getByText("کشورِ ذکرشده: ویتنام")).toBeVisible();
  await evidence.getByText("متن و منبع ادعای فروشنده", { exact: true }).click();
  await expect(
    evidence.locator("blockquote").filter({ hasText: /مستر/ }).first(),
  ).toBeVisible();
});

test("the reviewed high-copy declaration appears on its exact listing, not as a price guess", async ({
  page,
  request,
}) => {
  const slug = "asics-gel-nimbus-25";
  const data = await (
    await request.get(
      `/api/shoes/${slug}/offers?market=iran&page_size=48&sort=buying`,
    )
  ).json();
  const index = data.items.findIndex(
    (o: { quality?: { category: string } }) =>
      o.quality?.category === "high_copy",
  );
  expect(index).toBeGreaterThanOrEqual(0);
  const key = data.items[index].key;
  await page.goto(
    `/shoes/${slug}/evidence?market=iran&page=${Math.floor(index / 6) + 1}&offer=${key}#offer-${key}`,
  );
  const row = page.locator(`[data-offer-key="${key}"]`);
  await expect(row.getByText("کیفیت: های‌کپی", { exact: true })).toBeVisible();
  await expect(row.getByText("کشورِ ذکرشده: ویتنام")).toBeVisible();
  await row.getByText("متن و منبع ادعای فروشنده", { exact: true }).click();
  await expect(row.getByRole("blockquote")).toContainText(
    "هایکپی درجه یک ویتنامی",
  );
  await expect(row.getByText(/به گفتهٔ فروشنده/, { exact: true })).toBeVisible();
});
