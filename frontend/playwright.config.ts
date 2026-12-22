import { defineConfig } from "@playwright/test";
import path from "node:path";
process.env.PLAYWRIGHT_BROWSERS_PATH ||= path.resolve(
  process.cwd(),
  "../.local/playwright",
);
const live = process.env.RAD_E2E_LIVE === "1";
const lowStorage = process.env.RAD_E2E_LOW_STORAGE === "1";
if (live && process.env.RAD_E2E_ALLOW_PAID !== "I_ACCEPT_BOUNDED_PAID_TESTS") {
  throw new Error("Live browser tests require explicit paid-test acknowledgement; prefer the budgeted admin evaluator.");
}
const target = new URL(process.env.E2E_BASE_URL || "http://127.0.0.1:5173");
if (!["127.0.0.1", "localhost", "[::1]"].includes(target.hostname)) {
  throw new Error("Browser tests refuse non-loopback targets. Use isolated local test infrastructure.");
}
export default defineConfig({
  grepInvert: live ? undefined : process.env.RAD_E2E_SMALL_CATALOG === "1" ? /@live|@full-catalog/ : /@live/,
  testDir: "e2e",
  timeout: 45000,
  expect: { timeout: 10000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    extraHTTPHeaders: { DNT: "1" },
    baseURL: process.env.E2E_BASE_URL || "http://127.0.0.1:5173",
    launchOptions: { args: ["--enable-unsafe-swiftshader"] },
    trace: lowStorage ? "off" : "retain-on-failure",
    screenshot: lowStorage ? "off" : "only-on-failure",
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1440, height: 1000 } } },
    {
      name: "tablet",
      use: { viewport: { width: 820, height: 1180 }, hasTouch: true },
    },
    {
      name: "mobile",
      use: {
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
});
