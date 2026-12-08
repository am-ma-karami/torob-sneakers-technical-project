import { test, expect } from "@playwright/test";

test("catalog, exact color gallery and fullscreen mirror only reviewed shoe pixels", async ({
  page,
}) => {
  await page.goto("/shoes?q=adidas+Adizero+EVO+SL");
  const card = page.locator(".shoe-card").first();
  const photo = card.locator(".card-image-wrap img");
  await expect(photo).toHaveAttribute("data-shoe-mirrored", "true");
  await expect(photo).toHaveCSS("scale", "-1 1");
  await expect(card.locator(".card-title")).toHaveCSS("scale", "none");
  await page.goto("/shoes/adidas-adizero-evo-sl");
  const main = page.locator(".main-product-image img");
  await expect(main).toHaveAttribute("data-shoe-mirrored", "false");
  await expect(main).toHaveCSS("scale", "none");
  await page.getByRole("button", { name: /همه رنگ‌ها/ }).click();
  await page
    .getByRole("dialog", { name: "همه رنگ‌ها" })
    .getByRole("button", { name: "رنگ مشکی · JP7149", exact: true })
    .click();
  await expect(page).toHaveURL(/colorway=1986833/);
  await expect(main).toHaveAttribute("data-shoe-mirrored", "true");
  await expect(main).toHaveCSS("scale", "-1 1");
  const original = await main.getAttribute("src");
  expect(original).toMatch(/^https:\/\/cdn.runrepeat.com\/i\/adidas\//);
  await page.getByRole("button", { name: "باز کردن گالری تمام‌صفحه" }).click();
  const dialog = page.getByRole("dialog", { name: /گالری adidas/ });
  await expect(dialog.locator("img")).toHaveAttribute("src", original!);
  await expect(dialog.locator("img")).toHaveCSS("scale", "-1 1");
  await expect(dialog.locator(".gallery-dialog-controls span")).toHaveCSS(
    "scale",
    "none",
  );
  await page.keyboard.press("Escape");
  await expect(page.locator(".lab-chart img")).toHaveAttribute(
    "data-shoe-mirrored",
    "false",
  );
  await expect(page.locator(".lab-chart img")).toHaveCSS("scale", "none");
});

test("all featured defaults, thumbnails, 3D rendering and comparison share the dominant left direction", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const studio = page.locator(".home-showcase");
  for (const name of [
    "adidas Adizero EVO SL",
    "ASICS Novablast 6",
    "Saucony Endorphin Speed 5",
  ]) {
    await studio
      .getByRole("button", { name: `نمایش ${name}`, exact: true })
      .click();
    await expect(studio.locator(".home-shoe-poster")).toHaveAttribute(
      "alt",
      name,
    );
    await expect(studio.locator(".home-shoe-poster")).toHaveCSS(
      "scale",
      "-1 1",
    );
    await expect(studio.locator(".home-shoe-info h2")).toHaveCSS(
      "scale",
      "none",
    );
  }
  for (const thumb of await studio.locator(".home-model-picker img").all())
    await expect(thumb).toHaveCSS("scale", "-1 1");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await expect(studio.locator(".intro-orbit")).toHaveAttribute(
    "data-ready",
    "true",
  );
  await expect(studio.locator("canvas")).toHaveCSS("scale", "-1 1");
  await studio
    .getByRole("button", { name: "چرخش کفش به چپ", exact: true })
    .click();
  await expect(studio).toHaveAttribute("data-turn", "0.125");
  await studio
    .getByRole("button", { name: "بازنشانی زاویهٔ کفش", exact: true })
    .click();
  await expect(studio).toHaveAttribute("data-turn", "0");
  await page.goto("/compare?ids=40586,41349");
  await expect(page.locator(".comparison-photo img")).toHaveCount(2);
  for (const image of await page.locator(".comparison-photo img").all())
    await expect(image).toHaveCSS("scale", "-1 1");
  await expect(page.locator(".comparison-product b").first()).toHaveCSS(
    "scale",
    "none",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
