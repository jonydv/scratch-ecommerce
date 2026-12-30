import { execFileSync } from "node:child_process";
import path from "node:path";
import { expect, type Page, test } from "@playwright/test";
import { createAccount, emailText, expectAccessible } from "./helpers";

const REPOSITORY = path.resolve(__dirname, "../../..");

async function signInAsAdmin(page: Page) {
  const stamp = Date.now();
  const email = `contenidos-${stamp}@example.com`;
  const password = `clave larga de prueba ${stamp}`;
  await createAccount(page, "Coni Tenidos", email, password);
  const command = "compose --profile app exec -T api python -m scripts.grant_role";
  execFileSync("docker", [...command.split(" "), email, "admin"], { cwd: REPOSITORY });

  await page.goto("/backoffice/ingresar");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña").fill(password);
  await page.getByRole("button", { name: "Continuar" }).click();
  const text = await emailText(page, email, "Tu código para ingresar");
  await page.getByLabel("Código").fill(text.match(/\b\d{6}\b/)![0]);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByText("Ingresaste como Coni Tenidos")).toBeVisible();
}

// The page and the notice it writes are removed at the end, so the local store stays clean.
test("the team writes a page and a notice", async ({ page }) => {
  await signInAsAdmin(page);
  const notice = `Aviso de prueba ${Date.now()}`;
  const contact = page.locator("details").filter({ hasText: "Contacto" });

  await page.goto("/backoffice/contenidos");
  await expectAccessible(page);
  await contact.locator("summary").click();
  const body = contact.getByLabel("Texto");
  const previous = await body.inputValue();
  test.skip(previous !== "", "The contact page already has a text written by someone");

  await body.fill("Texto de prueba.");
  await contact.getByRole("checkbox", { name: "Publicada" }).click();
  await contact.getByRole("button", { name: "Guardar Contacto" }).click();
  await expect(contact.getByRole("status")).toContainText("guardados");

  await page.getByLabel("Texto del aviso").fill(notice);
  await page.getByRole("button", { name: "Guardar aviso" }).click();

  await page.goto("/");
  await expect(page.getByText(notice)).toBeVisible();
  await page.getByRole("contentinfo").getByRole("link", { name: "Contacto" }).click();
  await expect(page.getByText("Texto de prueba.")).toBeVisible();
  await expectAccessible(page);

  await page.goto("/backoffice/contenidos");
  await page.getByLabel("Texto del aviso").fill("");
  await page.getByRole("button", { name: "Guardar aviso" }).click();
  await contact.locator("summary").click();
  await contact.getByLabel("Texto").fill("");
  await contact.getByRole("checkbox", { name: "Publicada" }).click();
  await contact.getByRole("button", { name: "Guardar Contacto" }).click();
  await expect(contact.locator("summary")).toContainText("borrador");
});
