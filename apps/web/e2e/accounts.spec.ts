import { expect, test } from "@playwright/test";
import { createAccount, expectAccessible, linkFromEmail } from "./helpers";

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

test("save and remove a delivery address", async ({ page }) => {
  const email = `direcciones-${Date.now()}@example.com`;
  const password = `clave larga de prueba ${Date.now()}`;
  await createAccount(page, "Dora Ciones", email, password);
  await page.goto("/ingresar");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña").fill(password);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.getByRole("link", { name: "Mis direcciones" }).click();
  await expectAccessible(page);

  await page.getByLabel("Localidad").selectOption({ index: 1 });
  await page.getByLabel("Calle o camino").fill("Los Molles");
  await page.getByLabel("Cómo encontrar la casa").fill("Portón verde");
  await page.getByLabel("Teléfono").fill("2656 123456");
  await page.getByRole("button", { name: "Guardar dirección" }).click();
  await expect(page.getByRole("heading", { name: "Los Molles" })).toBeVisible();

  await page.getByRole("button", { name: /Quitar Los Molles/ }).click();
  await expect(page.getByText("Todavía no cargaste ninguna dirección.")).toBeVisible();
});

test("change the email and close the account", async ({ page }) => {
  const stamp = Date.now();
  const email = `antes-${stamp}@example.com`;
  const newEmail = `despues-${stamp}@example.com`;
  const password = `clave larga de prueba ${stamp}`;

  const signIn = async (address: string) => {
    await page.goto("/ingresar");
    await page.getByLabel("Email").fill(address);
    await page.getByLabel("Contraseña").fill(password);
    await page.getByRole("button", { name: "Ingresar" }).click();
    await expect(page).toHaveURL(/\/mi-cuenta$/);
  };

  await createAccount(page, "Ema Cambia", email, password);
  await signIn(email);

  await test.step("asks for the new address", async () => {
    await page.getByLabel("Email nuevo").fill(newEmail);
    await page.getByLabel("Tu contraseña, para confirmar").fill(password);
    await page.getByRole("button", { name: "Cambiar email" }).click();
    await expect(page.getByRole("status")).toContainText(newEmail);
    await expectAccessible(page);
  });

  await test.step("confirms it from there", async () => {
    await page.goto(await linkFromEmail(page, newEmail, "Confirmá tu email nuevo"));
    await expectAccessible(page);
    await page.getByRole("button", { name: "Usar este email" }).click();
    await expect(page.getByRole("status")).toContainText("Cambiaste tu email");
  });

  await test.step("closes the account", async () => {
    await signIn(newEmail);
    await page.getByRole("link", { name: "Cerrar mi cuenta" }).click();
    await expect(page.getByRole("heading", { name: "Cerrar mi cuenta" })).toBeVisible();
    await expectAccessible(page);
    await page.getByLabel("Tu contraseña, para confirmar").filter({ visible: true }).fill(password);
    await page.getByRole("button", { name: "Borrar mi cuenta" }).click();
    await expect(page.getByRole("status")).toContainText("Borramos tu cuenta");
    await page.goto("/mi-cuenta");
    await expect(page).toHaveURL(/\/ingresar$/);
  });
});

// Whether the button shows depends on the credentials of each environment; the API tests cover it.
test("a forged answer from Google is refused", async ({ page }) => {
  await page.goto("/ingresar/google/callback?code=forged&state=forged");
  await expect(page).toHaveURL(/\/ingresar\?error=google$/);
  await expect(page.getByRole("alert").filter({ hasText: "Google" })).toBeVisible();
  await expectAccessible(page);
});
