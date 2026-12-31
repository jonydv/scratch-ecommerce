import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const PAGES = ["/", "/no-such-page", "/arrepentimiento"];
const THEMES = ["light", "dark"] as const;
const NARROWEST_WIDTH_PX = 320;

for (const path of PAGES) {
  for (const colorScheme of THEMES) {
    test(`${path} has no accessibility violations, ${colorScheme} theme`, async ({ page }) => {
      await page.emulateMedia({ colorScheme });
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

      const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();

      expect(violations).toEqual([]);
    });
  }

  test(`${path} fits a narrow screen without horizontal scrolling`, async ({ page }) => {
    await page.setViewportSize({ width: NARROWEST_WIDTH_PX, height: 640 });
    await page.goto(path);

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );

    expect(overflow).toBeLessThanOrEqual(0);
  });
}

test("the theme follows the system until the person picks one, and is remembered", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  const background = () =>
    page.evaluate(() => getComputedStyle(document.body).backgroundColor.replaceAll(" ", ""));
  const light = await background();

  await page.getByRole("button", { name: "Cambiar entre tema claro y oscuro" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  const dark = await background();
  await page.reload();

  expect(dark).not.toBe(light);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  expect(await background()).toBe(dark);
});
