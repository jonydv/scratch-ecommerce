import { execFileSync } from "node:child_process";
import path from "node:path";
import { expect, test } from "@playwright/test";
import { createAccount, emailText, expectAccessible } from "./helpers";

const REPOSITORY = path.resolve(__dirname, "../../..");

/** The first administrator is made on the server, as in a real environment. */
function grantAdmin(email: string) {
  const command = "compose --profile app exec -T api python -m scripts.grant_role";
  execFileSync("docker", [...command.split(" "), email, "admin"], { cwd: REPOSITORY });
}

test("the team signs in with a code and manages roles", async ({ page }) => {
  const stamp = Date.now();
  const admin = `admin-${stamp}@example.com`;
  const worker = `deposito-${stamp}@example.com`;
  const password = `clave larga de prueba ${stamp}`;

  // Accounts from earlier runs stay, so each one is looked up by its email.
  const account = page.getByRole("listitem").filter({ hasText: worker });

  await createAccount(page, "Dario Deposito", worker, password);
  await createAccount(page, "Alma Admin", admin, password);
  grantAdmin(admin);

  await test.step("the backoffice asks to sign in", async () => {
    await page.goto("/backoffice");
    await expect(page).toHaveURL(/\/backoffice\/ingresar$/);
    await expectAccessible(page);
  });

  await test.step("password, then the emailed code", async () => {
    await page.getByLabel("Email").fill(admin);
    await page.getByLabel("Contraseña").fill(password);
    await page.getByRole("button", { name: "Continuar" }).click();
    await expect(page.getByLabel("Código")).toBeVisible();
    await expectAccessible(page);

    await page.getByLabel("Código").fill("sin código");
    await page.getByRole("button", { name: "Ingresar" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "código" })).toBeVisible();

    const text = await emailText(page, admin, "Tu código para ingresar");
    await page.getByLabel("Código").fill(text.match(/\b\d{6}\b/)![0]);
    await page.getByRole("button", { name: "Ingresar" }).click();
    await expect(page.getByText("Ingresaste como Alma Admin")).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("gives a role", async () => {
    await page.getByRole("link", { name: "Usuarios" }).click();
    await account.getByRole("checkbox", { name: "Depósito" }).click();
    await account.getByRole("button", { name: "Guardar roles" }).click();
    await expect(account.getByRole("status")).toContainText("Roles guardados");
    await expectAccessible(page);

    await page.reload();
    await expect(account.getByRole("checkbox", { name: "Depósito" })).toBeChecked();
  });

  await test.step("the change is in the audit log", async () => {
    await page.goto("/backoffice/auditoria");
    await expect(page.getByText("user.roles_changed").first()).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("signs out", async () => {
    await page.goto("/backoffice");
    await page.getByRole("button", { name: "Cerrar sesión" }).click();
    await expect(page).toHaveURL(/\/backoffice\/ingresar$/);
    await page.goto("/backoffice/usuarios");
    await expect(page).toHaveURL(/\/backoffice\/ingresar$/);
  });
});
