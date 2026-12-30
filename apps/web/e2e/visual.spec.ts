import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

type Entry = { id: string; type: "story" | "docs" };

const index = JSON.parse(readFileSync("storybook-static/index.json", "utf8")) as {
  entries: Record<string, Entry>;
};

for (const { id } of Object.values(index.entries).filter((entry) => entry.type === "story")) {
  for (const theme of ["light", "dark"] as const) {
    test(theme === "light" ? id : id + " dark", async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce", colorScheme: theme });
      // Wait for the story and its interactions to finish before looking at it.
      await page.addInitScript(() => {
        const root = window as unknown as { storyDone: Promise<void> };
        root.storyDone = new Promise((resolve) => {
          const timer = setInterval(() => {
            const channel = (
              window as unknown as {
                __STORYBOOK_ADDONS_CHANNEL__?: { on: (name: string, fn: () => void) => void };
              }
            ).__STORYBOOK_ADDONS_CHANNEL__;
            if (!channel) return;
            clearInterval(timer);
            channel.on("storyFinished", () => resolve());
          }, 1);
        });
      });
      await page.goto(`/iframe.html?id=${id}&viewMode=story`);
      await page.evaluate(() => (window as unknown as { storyDone: Promise<void> }).storyDone);
      await page.evaluate(() => document.fonts.ready);

      await expect(page).toHaveScreenshot(theme === "light" ? `${id}.png` : `${id}--dark.png`, {
        animations: "disabled",
      });
    });
  }
}
