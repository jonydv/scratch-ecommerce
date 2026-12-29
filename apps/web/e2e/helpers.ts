import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

const MAILBOX = "http://localhost:8025/api/v1";
const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

export async function expectAccessible(page: Page) {
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(violations).toEqual([]);
}

/** Waits for an email to arrive and returns its text. */
export async function emailText(page: Page, to: string, subject: string): Promise<string> {
  const query = encodeURIComponent(`to:${to} subject:"${subject}"`);
  let id = "";
  await expect
    .poll(async () => {
      const found = await (await page.request.get(`${MAILBOX}/search?query=${query}`)).json();
      id = found.messages[0]?.ID ?? "";
      return id;
    })
    .not.toBe("");
  const message = await (await page.request.get(`${MAILBOX}/message/${id}`)).json();
  return message.Text;
}

export async function linkFromEmail(page: Page, to: string, subject: string): Promise<string> {
  return (await emailText(page, to, subject)).match(/https?:\/\/\S+/)![0];
}

/** Registers and confirms an account. */
export async function createAccount(page: Page, name: string, email: string, password: string) {
  await page.goto("/registro");
  await page.getByLabel("Nombre y apellido").fill(name);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña").fill(password);
  await page.getByRole("button", { name: "Crear mi cuenta" }).click();
  await page.goto(await linkFromEmail(page, email, "Confirmá tu email"));
  await page.getByRole("button", { name: "Confirmar mi email" }).click();
  await expect(page.getByRole("status")).toContainText("confirmado");
}
