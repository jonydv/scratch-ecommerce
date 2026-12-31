import { defineConfig, devices } from "@playwright/test";

/**
 * Whole journeys against the running stack: web, API, database and mailbox.
 * Start it first with `docker compose --profile app up -d --build`.
 */
export default defineConfig({
  testDir: "e2e",
  testMatch: [
    "accounts.spec.ts",
    "staff.spec.ts",
    "catalog.spec.ts",
    "waiting-list.spec.ts",
    "store.spec.ts",
    "content.spec.ts",
    "checkout.spec.ts",
    "returns.spec.ts",
    "exchange.spec.ts",
  ],
  forbidOnly: Boolean(process.env.CI),
  use: { ...devices["Pixel 7"], baseURL: "http://localhost:3000", trace: "retain-on-failure" },
});
