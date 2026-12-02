import { test, expect, type Page } from "@playwright/test";

const emptySession = {
  version: 0,
  phase: "collecting",
  messages: [] as { role: string; content: string }[],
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
};
const conversation = {
  ...emptySession,
  version: 12,
  messages: Array.from({ length: 12 }, (_, index) => ({
    role: index % 2 ? "assistant" : "user",
    content:
      index % 2
        ? "پس یک کفش سبک برای پیاده‌روی می‌خوای. نرمی زیر پا هم برات مهمه؟"
        : "برای پیاده‌روی روزانه کفش سبک می‌خوام؛ دوست دارم پنجه‌اش جادار باشه.",
  })),
};

async function openAdvisor(page: Page, state = emptySession) {
  // Every advisor request is synthetic. Never call the paid provider from UI tests.
  await page.route("**/api/advisor/**", async (route) => {
    if (new URL(route.request().url()).pathname === "/api/advisor/session")
      return route.fulfill({ json: state });
    await route.abort();
    throw new Error("Unexpected advisor mutation");
  });
  await page.goto("/finder");
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "مشاور هوشمند", exact: false })
    .click();
  await expect(page.locator("#advisor-query")).toBeVisible();
}

test("Persian user messages are on the right and advisor messages on the left", async ({
  page,
}) => {
  await openAdvisor(page, conversation);
  await expect(page.locator(".advisor-reply-reveal")).toHaveCount(0);
  const user = await page.locator(".advisor-message.user").last().boundingBox();
  const advisor = await page
    .locator(".advisor-message.assistant")
    .last()
    .boundingBox();
  expect(user).not.toBeNull();
  expect(advisor).not.toBeNull();
  expect(user!.x + user!.width / 2).toBeGreaterThan(
    advisor!.x + advisor!.width / 2,
  );
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(await page.evaluate(() => window.innerWidth));
});

test("scrolling over the conversation also moves the page", async ({
  page,
}) => {
  await openAdvisor(page, conversation);
  const last = page.locator(".advisor-message").last();
  await last.scrollIntoViewIfNeeded();
  await page.locator(".advisor-messages").evaluate((log) => {
    log.scrollTop = log.scrollHeight;
  });
  await last.hover();
  const before = await page.evaluate(() => window.scrollY);
  await page.mouse.wheel(0, 360);
  await expect
    .poll(() => page.evaluate(() => window.scrollY))
    .toBeGreaterThan(before + 40);
});

test("composer shows the sent message while waiting and preserves keyboard editing and review", async ({
  page,
}) => {
  await openAdvisor(page);
  let release!: () => void;
  const waiting = new Promise<void>((resolve) => {
    release = resolve;
  });
  let submitted: { message: string; action: string } | undefined;
  await page.route("**/api/advisor/turn", async (route) => {
    submitted = route.request().postDataJSON();
    await waiting;
    await route.fulfill({
      json: {
        ...emptySession,
        version: 1,
        phase: "review",
        messages: [
          { role: "user", content: submitted!.message },
          { role: "assistant", content: "نیازهات رو بررسی کن و بعد تأیید کن." },
        ],
        requirements: {
          ...emptySession.requirements,
          preferences: { weight: "light" },
        },
      },
    });
  });
  const input = page.locator("#advisor-query");
  await page
    .getByRole("button", { name: "پیاده‌روی روزانه", exact: true })
    .click();
  await expect(input).toHaveValue("برای پیاده‌روی کفش می‌خوام.");
  expect(submitted).toBeUndefined();
  await input.fill("برای پیاده‌روی کفش می‌خوام.");
  await input.press("End");
  await input.press("Enter");
  await input.pressSequentially("سبک باشه.");
  await expect(input).toHaveValue("برای پیاده‌روی کفش می‌خوام.\nسبک باشه.");
  await input.press("Control+Enter");
  await expect(page.locator(".advisor-message.user").last()).toContainText(
    "سبک باشه",
  );
  await expect(
    page.locator(".advisor-waiting").getByRole("status"),
  ).toContainText("در حال بررسی");
  await expect(input).toHaveValue("");
  await expect(
    page.getByRole("button", { name: "ارسال به مشاور", exact: true }),
  ).toBeDisabled();
  release();
  await expect(page.locator(".advisor-reply-reveal")).toBeVisible();
  await expect(page.locator("#advisor-review")).toHaveCount(0);
  await expect(page.locator("#advisor-review")).toBeVisible();
  await expect(input).toHaveValue("");
  await expect(
    page.getByRole("button", { name: "تأیید و پیدا کردن کفش‌ها" }),
  ).toBeVisible();
  expect(submitted?.action).toBe("message");
});

for (const reducedMotion of ["no-preference", "reduce"] as const) {
  test(`fast responses stay distinct and can be read immediately (${reducedMotion})`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion });
    await openAdvisor(page);
    const answer =
      "یک کفش سبک برای پیاده‌روی روزانه می‌خوای. نرمی زیر پا و فضای جلوی پا رو هم در نظر می‌گیرم. قبل از جست‌وجو این نیازها رو بررسی کن و اگر درست بود تأیید کن.";
    let posts = 0;
    await page.route("**/api/advisor/turn", async (route) => {
      posts++;
      return route.fulfill({
        json: {
          ...emptySession,
          version: 1,
          phase: "review",
          messages: [
            { role: "user", content: "برای پیاده‌روی کفش سبک می‌خوام." },
            { role: "assistant", content: answer },
          ],
          requirements: {
            ...emptySession.requirements,
            preferences: { weight: "light" },
          },
        },
      });
    });
    await page
      .locator("#advisor-query")
      .fill("برای پیاده‌روی کفش سبک می‌خوام.");
    await page
      .getByRole("button", { name: "ارسال به مشاور", exact: true })
      .click();
    if (reducedMotion === "no-preference") {
      await expect(page.locator(".advisor-reply-reveal")).toBeVisible();
      await expect(page.locator("#advisor-review")).toHaveCount(0);
      const skip = page.getByRole("button", { name: "نمایش کامل پاسخ" });
      await skip.focus();
      await skip.press("Enter");
    }
    await expect(page.locator("#advisor-review")).toBeVisible();
    await expect(page.locator(".advisor-message.user")).toHaveCount(1);
    await expect(page.locator(".advisor-message.assistant")).toHaveText(
      `مشاور راد${answer}`,
    );
    await expect(page.locator("#advisor-query")).toBeEnabled();
    await expect(page.locator(".advisor-reply-reveal")).toHaveCount(0);
    expect(posts).toBe(1);
  });
}

test("price guidance is shown once in chat, keeps Persian labels and needs explicit consent", async ({
  page,
}) => {
  const text =
    "این جست‌وجو هنوز فیلتر قیمت فروشگاه‌ها نداره؛ می‌خوای بدون فیلتر قیمت ادامه بدیم؟";
  const state = {
    ...emptySession,
    phase: "clarifying",
    version: 3,
    messages: [
      { role: "user", content: "قیمتشم میخوام زیاد نباشه" },
      { role: "assistant", content: text },
    ],
    question: {
      kind: "price_unverified",
      text,
      choices: [{ id: "omit_unsupported", label: "ادامه بدون فیلتر قیمت" }],
    },
    requirements: {
      ...emptySession.requirements,
      hard_filters: { category: ["hiking-shoes"], weight_max: 250 },
      preferences: { cushion: "soft" },
      unsupported_requirements: ["A low price"],
    },
  };
  // An old saved session can carry the English provider clause; it must not leak here.
  await page.route("**/api/advisor/session", (route) =>
    route.fulfill({ json: state }),
  );
  let posts = 0;
  await page.route("**/api/advisor/turn", async (route) => {
    posts++;
    expect(route.request().postDataJSON().choice).toBe("omit_unsupported");
    return route.fulfill({
      json: {
        ...state,
        version: 4,
        phase: "review",
        question: null,
        requirements: { ...state.requirements, unsupported_requirements: [] },
      },
    });
  });
  await page.goto("/finder");
  await page
    .getByRole("group", { name: "روش جست‌وجو" })
    .getByRole("button", { name: "مشاور هوشمند", exact: false })
    .click();
  await expect(page.getByText(text, { exact: true })).toHaveCount(1);
  await expect(page.locator("#advisor-review")).toContainText("طبیعت‌گردی");
  await expect(page.locator(".advisor-panel")).not.toContainText(
    "hiking-shoes",
  );
  await expect(page.locator(".advisor-panel")).not.toContainText("A low price");
  expect(posts).toBe(0);
  await page
    .getByRole("button", { name: "ادامه بدون فیلتر قیمت", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "تأیید و پیدا کردن کفش‌ها" }),
  ).toBeVisible();
  await expect(page.locator("#advisor-review")).toContainText("250");
  expect(posts).toBe(1);
});
