import { expect, test } from "@playwright/test";
import { expectAccessible } from "./helpers";

test("someone joins the waiting list", async ({ page }) => {
  await page.goto("/");
  await expectAccessible(page);
  const submit = page.getByRole("button", { name: "Anotarme" });

  // The browser stops an incomplete form with its own message.
  await submit.click();
  const email = page.getByLabel("Tu email");
  expect(await email.evaluate((input: HTMLInputElement) => input.validity.valueMissing)).toBe(true);
  await expect(page).toHaveURL("/");

  await page.getByLabel("Tu email").fill(`espera-${Date.now()}@example.com`);
  await page.getByRole("checkbox", { name: /Acepto/ }).click();
  await submit.click();
  await expect(page.getByRole("status")).toContainText("Te vamos a avisar");
});
