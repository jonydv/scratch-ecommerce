import { defineConfig, devices } from "@playwright/test";

/**
 * Screenshots differ between operating systems, so the browser always runs in the
 * Playwright container: the same one here and in CI. See `pnpm visual:browser`.
 */
export default defineConfig({
  testDir: "e2e",
  testMatch: "visual.spec.ts",
  forbidOnly: Boolean(process.env.CI),
  snapshotPathTemplate: "{testDir}/__screenshots__/{arg}{ext}",
  updateSnapshots: "none",
  use: {
    ...devices["Desktop Chrome"],
    viewport: { width: 390, height: 640 },
    baseURL: "http://localhost:6007",
    connectOptions: { wsEndpoint: "ws://127.0.0.1:3033/", exposeNetwork: "<loopback>" },
  },
  webServer: {
    command: "node scripts/serve-storybook.mjs",
    url: "http://127.0.0.1:6007",
    reuseExistingServer: false,
  },
});
