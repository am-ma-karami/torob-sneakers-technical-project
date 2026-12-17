import { test, expect } from "@playwright/test";
import { value } from "../src/lib/format";

const ids = [40586, 41349, 40830];
const names = [
  "adidas Adizero EVO SL",
  "ASICS Novablast 6",
  "Saucony Endorphin Speed 5",
];

test("the first view explains RAD and switches the three selected photographic 3D models", async ({
  page,
}) => {
  const shaderErrors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error" && /WebGL|shader/i.test(message.text()))
      shaderErrors.push(message.text());
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "کفشی که بهحرکت تو می‌آید.",
  );
  await expect(
    page.getByRole("link", { name: "کفش مناسبم را پیدا کن" }),
  ).toBeInViewport();
  await expect(page.getByText("لایه‌ها را جدا کن.")).toHaveCount(0);
  const studio = page.locator(".home-showcase");
  await expect(studio).toHaveAttribute("data-renderer", "photo-textured-3d");
  for (const [index, id] of ids.entries()) {
    await studio
      .getByRole("button", { name: `نمایش ${names[index]}`, exact: true })
      .click();
    await expect(studio).toHaveAttribute("data-shoe-id", String(id));
    await expect(studio.locator(".home-shoe-info h2")).toHaveText(names[index]);
    await expect(studio.locator(".intro-orbit")).toHaveAttribute(
      "data-ready",
      "true",
    );
    await expect(
      studio.getByRole("img", { name: `نمای سه‌بعدی ${names[index]}` }),
    ).toBeVisible();
    await expect(studio.locator(".home-shoe-info dl > div")).toHaveCount(3);
    await expect(
      studio.getByRole("link", { name: "جزئیات و منابع اندازه‌گیری" }),
    ).toHaveAttribute(
      "href",
      new RegExp(
        [
          "adidas-adizero-evo-sl",
          "asics-novablast-6",
          "saucony-endorphin-speed-5",
        ][index],
      ),
    );
  }
  expect(shaderErrors).toEqual([]);
  await studio
    .getByRole("button", { name: "کفش منتخب بعدی", exact: true })
    .click();
  await expect(studio).toHaveAttribute("data-shoe-id", String(ids[0]));
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("drag and keyboard controls rotate on demand while native wheel scroll stays free", async ({
  page,
}) => {
  await page.goto("/");
  const studio = page.locator(".home-showcase");
  await expect(studio.locator(".intro-orbit")).toHaveAttribute(
    "data-ready",
    "true",
  );
  const surface = studio.locator(".home-shoe-surface");
  await surface.scrollIntoViewIfNeeded();
  const box = (await surface.boundingBox())!;
  await page.mouse.move(box.x + box.width * 0.35, box.y + box.height * 0.45);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.7, box.y + box.height * 0.45, {
    steps: 8,
  });
  await page.mouse.up();
  const angle = await studio.getAttribute("data-turn");
  expect(Number(angle)).not.toBe(0);
  await page.waitForTimeout(200);
  await expect(studio).toHaveAttribute("data-turn", angle!);
  await studio.getByRole("button", { name: "بازنشانی زاویهٔ کفش" }).click();
  await expect(studio).toHaveAttribute("data-turn", "0");
  const rotate = studio.getByRole("button", { name: "چرخش کفش به چپ" });
  await rotate.focus();
  await page.keyboard.press("Enter");
  await expect(studio).toHaveAttribute("data-turn", "0.125");
  await page.evaluate(() => scrollTo(0, 0));
  await surface.hover();
  await page.mouse.wheel(0, 650);
  await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(100);
  expect(
    Math.abs(Number(await studio.getAttribute("data-scroll-turn"))),
  ).toBeLessThanOrEqual(0.035);
  await expect(studio).toHaveAttribute("data-shoe-id", String(ids[0]));
});

test("touch scroll is native and reduced motion keeps one stable photo with model selection", async ({
  page,
}, info) => {
  await page.goto("/");
  const studio = page.locator(".home-showcase");
  await expect(studio.locator(".intro-orbit")).toHaveAttribute(
    "data-ready",
    "true",
  );
  if (info.project.name !== "desktop") {
    const surface = studio.locator(".home-shoe-surface");
    await surface.scrollIntoViewIfNeeded();
    const rect = (await surface.boundingBox())!;
    const startY = await page.evaluate(() => scrollY);
    const touch = await page.context().newCDPSession(page);
    const x = Math.round(rect.x + rect.width * 0.5),
      y = Math.round(Math.min(rect.y + rect.height * 0.8, 650));
    await touch.send("Input.dispatchTouchEvent", {
      type: "touchStart",
      touchPoints: [{ x, y }],
    });
    for (const amount of [25, 70, 130, 180])
      await touch.send("Input.dispatchTouchEvent", {
        type: "touchMove",
        touchPoints: [{ x, y: y - amount }],
      });
    await touch.send("Input.dispatchTouchEvent", {
      type: "touchEnd",
      touchPoints: [],
    });
    await expect
      .poll(() => page.evaluate(() => scrollY))
      .toBeGreaterThan(startY + 40);
    await touch.detach();
  }
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(studio).toHaveAttribute("data-renderer", "catalog-photo");
  await expect(studio.locator("canvas")).toHaveCount(0);
  for (const name of names) {
    await studio
      .getByRole("button", { name: `نمایش ${name}`, exact: true })
      .click();
    await expect(studio.locator(".home-shoe-info h2")).toHaveText(name);
    await expect(studio.locator(".home-shoe-poster")).toHaveAttribute(
      "alt",
      name,
    );
  }
});

test("a missing model retains its photograph, geometry and free scrolling", async ({
  page,
}) => {
  await page.route("**/media/studio/*/shoe.glb", (route) => route.abort());
  await page.goto("/");
  const studio = page.locator(".home-showcase");
  await expect(studio).toHaveAttribute("data-renderer", "catalog-photo");
  await expect(studio.locator(".home-shoe-poster")).toHaveAttribute(
    "src",
    /\/media\/studio\//,
  );
  await expect(studio.locator(".home-shoe-poster")).toBeVisible();
  await studio
    .getByRole("button", { name: `نمایش ${names[1]}`, exact: true })
    .click();
  await expect(studio.locator(".home-shoe-info h2")).toHaveText(names[1]);
  await page.mouse.wheel(0, 750);
  await expect.poll(() => page.evaluate(() => scrollY)).toBeGreaterThan(0);
});

test("real categories, search, finder and measured comparison keep the existing routes", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const quick = page.locator(".home-quick-start");
  await expect(quick.locator(".home-activity-links a")).toHaveCount(8);
  for (const [name, category] of [
    ["بسکتبال", "basketball-shoes"],
    ["تنیس", "tennis-shoes"],
    ["طبیعت‌گردی", "hiking-shoes"],
    ["بوت کوهنوردی", "hiking-boots"],
  ]) {
    await expect(
      quick.getByRole("link", { name, exact: true }),
    ).toHaveAttribute("href", `/shoes?category=${category}`);
  }
  if (page.viewportSize()!.width > 760) {
    const tops = await quick
      .locator(".home-activity-links a")
      .evaluateAll((links) =>
        links.map((link) => link.getBoundingClientRect().top),
      );
    expect(new Set(tops.slice(0, 4)).size).toBe(1);
    expect(new Set(tops.slice(4)).size).toBe(1);
    expect(tops[4]).toBeGreaterThan(tops[0]);
  }
  const taxonomy = await (await page.request.get("/api/taxonomy")).json();
  await expect(quick.locator(".home-catalog-count bdi")).toHaveText(
    new Intl.NumberFormat("en-US").format(taxonomy.total),
  );
  await quick.getByRole("link", { name: "پیاده‌روی", exact: true }).click();
  await expect(page).toHaveURL(/\/shoes\?category=walking-shoes/);
  await expect(page.locator(".shoe-card").first()).toBeVisible();
  await page.goBack();
  await page.getByLabel("مدل یا برند خاصی در ذهن داری؟").fill("Pegasus");
  await page.getByRole("button", { name: "جستجو در کاتالوگ" }).click();
  await expect(page).toHaveURL(/\/shoes\?q=Pegasus/);
  await expect(page.getByRole("searchbox")).toHaveValue("Pegasus");
  await page.goBack();
  await page
    .getByRole("link", { name: "پیدا کردن کفش من", exact: true })
    .click();
  await expect(page).toHaveURL(/\/finder$/);
  await expect(page.getByRole("group", { name: "روش جست‌وجو" })).toBeVisible();
  await page.goBack();
  await page.locator(".home-comparison-slot").scrollIntoViewIfNeeded();
  const table = page.locator(".home-compare-table");
  await expect(table).toBeVisible();
  const data = await (
    await page.request.get("/api/compare?ids=40586&ids=41349")
  ).json();
  for (const [label, key] of [
    ["وزن", "weight_g"],
    ["دراپ", "drop_mm"],
    ["ارتفاع پاشنه", "heel_stack_mm"],
  ]) {
    const row = table.getByRole("row").filter({
      has: page.getByRole("rowheader", { name: new RegExp(label) }),
    });
    await expect(row.getByRole("cell")).toHaveText(
      ids.slice(0, 2).map((id) => {
        const metric = data.items.find(
          (item: { shoe_id: number }) => item.shoe_id === id,
        ).metrics[key];
        return metric?.value == null
          ? "ثبت نشده"
          : value(metric.value, metric.unit);
      }),
    );
  }
  await expect(page.locator(".home-compare-products img")).toHaveCount(2);
  const compareEntry = page.getByRole("link", { name: "رفتن به بخش مقایسه" });
  await expect(compareEntry).toHaveAttribute("href", "/compare");
  await compareEntry.click();
  await expect(page).toHaveURL(/\/compare\/select$/);
  await expect(
    page.getByRole("heading", { name: "مقایسه کفش‌ها", exact: true }),
  ).toBeVisible();
  await expect(page.locator(".picker-selection li")).toHaveCount(0);
  await expect(page.locator(".comparison-scroll")).toHaveCount(0);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("late product data keeps hero geometry and missing measurements remain unknown", async ({
  page,
}) => {
  let release!: () => void;
  const held = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/featured", async (route) => {
    await held;
    await route.continue();
  });
  await page.route("**/api/compare?*", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    for (const shoe of data.items)
      for (const key of ["weight_g", "drop_mm", "heel_stack_mm"])
        delete shoe.metrics[key];
    await route.fulfill({ response, json: data });
  });
  try {
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    const before = (await page.locator(".home-quick-start").boundingBox())!.y;
    release();
    await expect(page.locator(".home-shoe-info h2")).toHaveText(names[0]);
    const after = (await page.locator(".home-quick-start").boundingBox())!.y;
    expect(Math.abs(after - before)).toBeLessThan(2);
    await page.locator(".home-comparison-slot").scrollIntoViewIfNeeded();
    await expect(page.locator(".home-compare-table tbody td")).toHaveText(
      Array(6).fill("ثبت نشده"),
    );
  } finally {
    release();
    // Drain both StrictMode fetches before closing the page; a late route callback
    // must not fail the next test or skip an unrelated file.
    await page.unrouteAll({ behavior: "wait" });
  }
});
