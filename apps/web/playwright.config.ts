import { defineConfig, devices } from "@playwright/test";

/** Whole pages, on a phone and on a computer. */
export default defineConfig({
  testDir: "e2e",
  testMatch: "pages.spec.ts",
  forbidOnly: Boolean(process.env.CI),
  use: { baseURL: "http://127.0.0.1:3100" },
  projects: [
    { name: "mobile", use: devices["Pixel 7"] },
    { name: "desktop", use: devices["Desktop Chrome"] },
  ],
  webServer: {
    command: "node scripts/serve-standalone.mjs",
    url: "http://127.0.0.1:3100",
    reuseExistingServer: false,
  },
});
