import { test, expect } from "@playwright/test";
for (const width of [360, 390, 768, 1280]) {
  test(`gallery, comparison and advisor entry at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/shoes/adidas-adizero-evo-sl");
    for (const link of await page
      .getByRole("navigation", { name: "ناوبری اصلی" })
      .getByRole("link")
      .all()) {
      if (!(await link.isVisible())) continue;
      const area = (await link.boundingBox())!;
      expect(area.width).toBeGreaterThanOrEqual(44);
      expect(area.height).toBeGreaterThanOrEqual(44);
    }
    const title = page.locator(".product-heading h1");
    await expect(title).toHaveText("adidas Adizero EVO SL");
    if (width <= 900)
      expect((await title.boundingBox())!.y).toBeLessThan(
        (await page.locator(".gallery").boundingBox())!.y,
      );
    expect(
      await page
        .locator(".gallery-colors")
        .evaluate((el) => el.scrollHeight <= el.clientHeight + 1),
    ).toBe(true);
    const opener = page.getByRole("button", { name: /همه رنگ‌ها/ });
    await opener.click();
    const colors = page.getByRole("dialog", { name: "همه رنگ‌ها" });
    await expect(colors).toBeVisible();
    await expect(
      colors.getByRole("button", { name: "بستن انتخاب رنگ" }),
    ).toBeFocused();
    await colors.getByRole("button").last().focus();
    await page.keyboard.press("Tab");
    expect(
      await colors.evaluate((el) => el.contains(document.activeElement)),
    ).toBe(true);
    await page.keyboard.press("Escape");
    await expect(opener).toBeFocused();
    await opener.click();
    await colors
      .getByRole("button", { name: "رنگ مشکی · JP7149", exact: true })
      .click();
    await expect(page).toHaveURL(/colorway=1986833/);
    await expect(page.locator(".main-product-image img")).toHaveAttribute(
      "src",
      /\/i\/adidas\//,
    );
    await expect(page.locator(".gallery-color-summary")).toContainText(
      "JP7149",
    );
    await expect(opener).toBeFocused();
    await opener.click();
    await colors
      .getByRole("button", { name: "تصاویر عمومی", exact: true })
      .click();
    await expect(page).not.toHaveURL(/colorway=/);
    await page
      .getByRole("button", { name: "باز کردن گالری تمام‌صفحه" })
      .click();
    await expect(
      page.getByRole("dialog", { name: /گالری adidas/ }),
    ).toBeVisible();
    await page.keyboard.press("Escape");
    await page.goto("/compare?ids=40586,41349");
    const scroll = page.locator(".comparison-scroll");
    await expect(page.locator(".comparison-product")).toHaveCount(2);
    expect(
      await scroll.evaluate((el) => el.scrollWidth <= el.clientWidth + 2),
    ).toBe(true);
    await scroll.scrollIntoViewIfNeeded();
    for (const cell of await page.locator(".comparison-product").all()) {
      const box = (await cell.boundingBox())!;
      expect(box.x).toBeGreaterThanOrEqual(0);
      expect(box.x + box.width).toBeLessThanOrEqual(width);
    }
    await page.evaluate(() => window.scrollBy(0, 600));
    const bar = (await page.locator(".comparison-follow").boundingBox())!;
    const header = (await page.locator(".site-header").boundingBox())!;
    expect(Math.abs(bar.y - (header.y + header.height))).toBeLessThan(2);
    await page.goto("/compare?ids=40586,41349,40830,40390");
    await expect(page.locator(".comparison-product")).toHaveCount(4);
    await expect(page.locator(".comparison-scroll-hint")).toBeVisible();
    await scroll.evaluate((el) => {
      el.scrollLeft = -el.scrollWidth;
    });
    await expect(page.locator(".comparison-section")).toHaveAttribute(
      "data-before",
      "true",
    );
    await expect
      .poll(() =>
        page.locator(".comparison-follow").evaluate((el) => el.scrollLeft),
      )
      .toBeLessThan(-10);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    // Synthetic session, no inference or main-database writes.
    await page.route("**/api/advisor/**", (route) =>
      route.fulfill({
        json: {
          version: 0,
          phase: "collecting",
          messages: [],
          question: null,
          conflicts: [],
          requirements: {
            hard_filters: {},
            preferences: {},
            unsupported_requirements: [],
          },
          result: null,
          result_at: null,
          expires_at: "2099-01-01",
          turns_remaining: 24,
        },
      }),
    );
    await page.goto("/finder");
    await page
      .getByRole("group", { name: "روش جست‌وجو" })
      .getByRole("button", { name: /مشاور هوشمند/ })
      .click();
    await expect(page.locator("#advisor-title")).toBeFocused();
    await expect(page.locator("#advisor-query")).toBeInViewport();
    await expect(page.locator("#advisor-query")).not.toBeFocused();
    expect(
      (await page.locator("#advisor-title").boundingBox())!.y,
    ).toBeGreaterThanOrEqual(header.height);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  });
}
