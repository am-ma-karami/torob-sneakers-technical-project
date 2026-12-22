import { test, expect } from "@playwright/test";

test.skip(process.env.RAD_E2E_PUBLIC_DEMO !== "1", "Explicit public-demo browser profile only");
const sample = "/demo/shoe.webp";

async function checkImages(page: import("@playwright/test").Page, selector: string) {
  const images=page.locator(selector);
  await expect(images.first()).toBeVisible();
  for (const image of await images.all()) {
    await image.scrollIntoViewIfNeeded();
    await expect(image).toHaveAttribute("src",sample);
    await expect.poll(() => image.evaluate((el: HTMLImageElement) => el.complete && el.naturalWidth>0)).toBe(true);
  }
}

test("home identifies the sample and fetches no missing photo or 3D assets",async({page})=>{
  const bad:string[]=[];
  page.on("response",response=>{
    const url=new URL(response.url());
    if (/\.(webp|jpg|jpeg|png|glb)$/.test(url.pathname) &&
       (response.status()>=400 || !["127.0.0.1","localhost"].includes(url.hostname) ||
        (!url.pathname.startsWith("/media/brands/") && url.pathname!==sample))) bad.push(url.pathname);
  });
  await page.goto("/");
  await expect(page.getByRole("note")).toContainText("تصویر نمونه");
  await expect(page.locator(".home-shoe-info h2")).toBeVisible();
  await page.getByRole("button",{name:"توقف پخش خودکار کفش‌ها",exact:true}).click();
  await checkImages(page,".home-showcase img");
  await expect(page.locator(".home-showcase canvas")).toHaveCount(0);
  const before=(await page.locator(".home-shoe-info h2").textContent())!.trim();
  await page.getByRole("button",{name:"کفش منتخب بعدی",exact:true}).click();
  await expect(page.locator(".home-shoe-info h2")).not.toHaveText(before);
  await expect(page.locator(".home-photo-slide").getByRole("img",{name:before,exact:true})).toHaveCount(0);
  await checkImages(page,".home-showcase img");
  expect(bad).toEqual([]);
});

test("catalog keeps real model filtering and opens a product with the sample photograph",async({page})=>{
  await page.goto("/shoes?brand=Nike");
  const first=page.locator(".card-primary-link").first();
  await expect(first).toBeVisible();
  const title=(await first.locator(".card-title").textContent())!.trim();
  expect(title).toContain("Nike");
  await checkImages(page,".shoe-card img");
  await first.click();
  await expect(page.locator("main h1")).toContainText(title);
  await checkImages(page,".main-product-image img");
});

test("product keeps exact color selection and sourced anatomy without downloading color photos",async({page})=>{
  await page.goto("/shoes/adidas-adizero-evo-sl");
  await page.getByRole("button",{name:/همه رنگ‌ها/}).click();
  const dialog=page.getByRole("dialog",{name:"همه رنگ‌ها"});
  await expect(dialog).toBeVisible();
  await dialog.getByRole("button",{name:"رنگ مشکی · JP7149",exact:true}).click();
  await expect(page).toHaveURL(/colorway=1986833/);
  await checkImages(page,".main-product-image img");
  await page.getByRole("button",{name:"لایه‌های جدا",exact:true}).click();
  const upper=page.getByRole("button",{name:"انتخاب رویه",exact:true});
  await upper.click();
  await expect(upper).toHaveAttribute("aria-pressed","true");
});

test("comparison shows separate real measurements and one sample for both models",async({page})=>{
  await page.goto("/compare?ids=40586,41349");
  await expect(page.getByRole("heading",{name:"تفاوت‌ها را ببین. انتخاب خودت را پیدا کن.",exact:true})).toBeVisible();
  await checkImages(page,".comparison-photo img");
  await expect(page.locator("main")).toContainText("223");
  await expect(page.locator("main")).toContainText("249");
  const select=page.getByRole("combobox",{name:"رنگ adidas Adizero EVO SL"});
  await select.selectOption("1986833");
  await expect(page).toHaveURL(/variant_40586=1986833/);
});

test("manual finder and readiness work without a provider key or query-model weights",async({page})=>{
  const ready=await page.request.get("/api/ready");
  expect(ready.status()).toBe(200);
  expect((await ready.json()).shoes).toBe(1167);
  const result=await page.request.post("/api/search",{data:{q:"",mode:"advanced",hard_filters:{category:["running-shoes"],weight_max:250}}});
  expect(result.status()).toBe(200);
  const body=await result.json();
  expect(body.items.length).toBeGreaterThan(0);
  expect(body.status).toBe("ok");
  expect(body.applied_hard_filters.weight_max).toBe(250);
  expect(body.items.every((item:{weight_g:number,categories:string[]})=>Number.isFinite(item.weight_g) && item.weight_g<=250 && item.categories.includes("running-shoes"))).toBe(true);
  await page.goto("/finder");
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.getByRole("note")).toBeVisible();
});
