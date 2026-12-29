import { fileURLToPath } from "node:url";
import { storybookTest } from "@storybook/addon-vitest/vitest-plugin";
import { playwright } from "@vitest/browser-playwright";
import { defineConfig } from "vitest/config";

const fromHere = (path: string) => fileURLToPath(new URL(path, import.meta.url));

export default defineConfig({
  test: {
    projects: [
      {
        resolve: { alias: { "@": fromHere("./src") } },
        test: { name: "unit", include: ["src/**/*.test.{ts,tsx}"] },
      },
      {
        // Each story runs in a real browser, with its interactions and the axe check.
        plugins: [storybookTest({ configDir: fromHere("./.storybook") })],
        test: {
          name: "components",
          browser: {
            enabled: true,
            headless: true,
            provider: playwright(),
            instances: [{ browser: "chromium" }],
          },
        },
      },
    ],
  },
});
