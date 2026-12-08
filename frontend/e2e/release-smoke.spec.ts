import { test, expect } from "@playwright/test";

test("real API preserves manual constraints and authorization boundaries", async ({ request }) => {
  const ready = await request.get("/api/ready");
  expect(ready.status()).toBe(200);
  expect((await ready.json()).status).toBe("ready");
  const search = await request.post("/api/search", {
    data: { hard_filters: { brand: ["Nike"], weight_max: 290 } },
  });
  expect(search.status()).toBe(200);
  const result = await search.json();
  expect(result.returned).toBeGreaterThan(0);
  for (const shoe of result.items) {
    expect(shoe.brand).toBe("Nike");
    expect(shoe.weight_g).toBeLessThanOrEqual(290);
  }
  expect((await request.get("/api/admin/session")).status()).toBe(401);
  expect((await request.post("/api/search", {
    headers: { Origin: "https://untrusted.invalid" }, data: { q: "shoe" },
  })).status()).toBe(403);
});

test("HTML entry status and SEO use actual catalog identity", async ({ request }) => {
  const page = await request.get("/api/pages/shoes/adidas-adizero-evo-sl");
  expect(page.status()).toBe(200);
  expect(await page.text()).toContain("adidas Adizero EVO SL | راد");
  const absent = await request.get("/api/pages/shoes/a-product-that-does-not-exist");
  expect(absent.status()).toBe(404);
  expect(await absent.text()).toContain('content="noindex,follow"');
  const sitemap = await request.get("/api/sitemap.xml");
  expect(sitemap.headers()["content-type"]).toContain("application/xml");
  expect(await sitemap.text()).toContain("/shoes/adidas-adizero-evo-sl</loc>");
});
