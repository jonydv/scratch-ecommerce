import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const MAILBOX = "http://localhost:8025/api/v1";
const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function expectAccessible(page: Page) {
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  expect(violations).toEqual([]);
}

/** Waits for an email to arrive and returns the link inside it. */
async function linkFromEmail(page: Page, to: string, subject: string): Promise<string> {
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
  return message.Text.match(/https?:\/\/\S+/)[0];
}

test("register, verify, sign in, and recover the password", async ({ page }) => {
  const email = `prueba-${Date.now()}@example.com`;
  const password = `clave larga de prueba ${Date.now()}`;
  const nextPassword = `otra clave de prueba ${Date.now()}`;

  await test.step("a short password is explained next to the field", async () => {
    await page.goto("/registro");
    await expectAccessible(page);
    await page.getByLabel("Nombre y apellido").fill("Ana Prueba");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Contraseña").fill("corta");
    await page.getByRole("button", { name: "Crear mi cuenta" }).click();
    await expect(page.getByLabel("Contraseña")).toHaveAccessibleDescription(/al menos 12/);
    await expect(page.getByLabel("Email")).toHaveValue(email);
    await expectAccessible(page);
  });

  await test.step("registers", async () => {
    await page.getByLabel("Contraseña").fill(password);
    await page.getByRole("button", { name: "Crear mi cuenta" }).click();
    await expect(page.getByRole("status")).toContainText(email);
  });

  await test.step("cannot sign in before confirming", async () => {
    await page.goto("/ingresar");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Contraseña").fill(password);
    await page.getByRole("button", { name: "Ingresar" }).click();
    // Next.js adds an empty alert of its own to announce navigations.
    await expect(page.getByRole("alert").filter({ hasText: "confirmaste" })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("confirms the email with a button", async () => {
    await page.goto(await linkFromEmail(page, email, "Confirmá tu email"));
    await expectAccessible(page);
    await page.getByRole("button", { name: "Confirmar mi email" }).click();
    await expect(page.getByRole("status")).toContainText("confirmado");
  });

  await test.step("signs in, using only the keyboard", async () => {
    await page.goto("/ingresar");
    await expectAccessible(page);
    await page.getByLabel("Email").focus();
    await page.keyboard.type(email);
    await page.keyboard.press("Tab");
    await page.keyboard.type(password);
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/\/mi-cuenta$/);
    await expect(page.getByText("Ana Prueba")).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("the session cookie is hidden from scripts", async () => {
    const [cookie] = await page.context().cookies();
    expect(cookie).toMatchObject({ name: "session", httpOnly: true, sameSite: "Lax" });
    expect(await page.evaluate(() => document.cookie + localStorage.length)).toBe("0");
  });

  await test.step("signs out", async () => {
    await page.getByRole("button", { name: "Cerrar sesión" }).click();
    await expect(page).toHaveURL(/\/ingresar$/);
    // Next.js keeps visited pages alive: a typed password must not come back.
    await expect(page.getByLabel("Contraseña").filter({ visible: true })).toHaveValue("");
    await page.goto("/mi-cuenta");
    await expect(page).toHaveURL(/\/ingresar$/);
  });

  await test.step("recovers the password and ends up signed in", async () => {
    await page.goto("/olvide-mi-contrasena");
    await expectAccessible(page);
    await page.getByLabel("Email").fill(email);
    await page.getByRole("button", { name: "Enviarme el enlace" }).click();
    await expect(page.getByRole("status")).toContainText(email);

    await page.goto(await linkFromEmail(page, email, "Elegí una contraseña nueva"));
    await expectAccessible(page);
    await page.getByLabel("Contraseña nueva").filter({ visible: true }).fill(nextPassword);
    await page.getByRole("button", { name: "Guardar contraseña" }).click();
    await expect(page).toHaveURL(/\/mi-cuenta$/);
  });

  await test.step("changes the password from the account", async () => {
    await page.getByLabel("Contraseña actual").fill("no es esta clave");
    await page.getByLabel("Contraseña nueva").filter({ visible: true }).fill(password);
    await page.getByRole("button", { name: "Cambiar contraseña" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "no son correctos" })).toBeVisible();

    await page.getByLabel("Contraseña actual").fill(nextPassword);
    await page.getByLabel("Contraseña nueva").filter({ visible: true }).fill(password);
    await page.getByRole("button", { name: "Cambiar contraseña" }).click();
    await expect(page.getByRole("status")).toContainText("Cambiaste tu contraseña");
  });
});
