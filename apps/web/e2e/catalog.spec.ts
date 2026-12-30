import { execFileSync } from "node:child_process";
import path from "node:path";
import { expect, type Page, test } from "@playwright/test";
import { createAccount, emailText, expectAccessible } from "./helpers";

const REPOSITORY = path.resolve(__dirname, "../../..");
// A 40 x 30 red picture.
const PHOTO = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAACgAAAAeCAIAAADRv8uKAAAAQUlEQVR4nO3QwQ0AMAyDwJT9d07fXoB8zAIn8XZu4sidwlp4VFZYC4/KCmvhUVlhLTwqK6yFR2WFtfCorLDW2eoP10YBO0pqtFEAAAAASUVORK5CYII=",
  "base64",
);

async function signInAsAdmin(page: Page) {
  const stamp = Date.now();
  const email = `catalogo-${stamp}@example.com`;
  const password = `clave larga de prueba ${stamp}`;
  await createAccount(page, "Cata Logo", email, password);
  const command = "compose --profile app exec -T api python -m scripts.grant_role";
  execFileSync("docker", [...command.split(" "), email, "admin"], { cwd: REPOSITORY });

  await page.goto("/backoffice/ingresar");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña").fill(password);
  await page.getByRole("button", { name: "Continuar" }).click();
  const text = await emailText(page, email, "Tu código para ingresar");
  await page.getByLabel("Código").fill(text.match(/\b\d{6}\b/)![0]);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByText("Ingresaste como Cata Logo")).toBeVisible();
  return stamp;
}

test("the team loads a product and publishes it", async ({ page }) => {
  const stamp = await signInAsAdmin(page);
  const category = `Cocina ${stamp}`;
  const name = `Taza ${stamp}`;

  await test.step("creates a category", async () => {
    await page.goto("/backoffice/categorias");
    await page.getByLabel("Nombre de la categoría").fill(category);
    await page.getByRole("button", { name: "Crear categoría" }).click();
    await expect(page.getByRole("listitem").filter({ hasText: category })).toBeVisible();
    await expectAccessible(page);

    const row = page.getByRole("listitem").filter({ hasText: category });
    await row.locator("summary").click();
    await row.getByLabel(`Elegir foto para ${category}`).setInputFiles({
      name: "categoria.png",
      mimeType: "image/png",
      buffer: PHOTO,
    });
    await row.getByRole("button", { name: `Guardar foto de ${category}` }).click();
    await expect(row.getByRole("button", { name: `Quitar foto de ${category}` })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("creates the product", async () => {
    await page.goto("/backoffice/productos/nuevo");
    await page.getByLabel("Nombre").fill(name);
    await page.getByLabel("Categoría").selectOption({ label: category });
    await page.getByLabel("Descripción").fill("Cerámica esmaltada.");
    await expectAccessible(page);
    await page.getByRole("checkbox", { name: "Destacarlo en la portada" }).click();
    await page.getByRole("button", { name: "Crear producto" }).click();
    await expect(page.getByRole("heading", { name })).toBeVisible();
    await expect(page.getByText("Para publicarlo falta")).toBeVisible();
    await expect(page.getByRole("checkbox", { name: "Destacarlo en la portada" })).toBeChecked();
  });

  await test.step("keeps what was typed when something is wrong", async () => {
    await page.getByLabel("Precio en pesos").fill("1500.50");
    await page.getByRole("button", { name: "Guardar variante" }).click();
    await expect(page.getByText("Escribilo como 1500 o 1.500,50.")).toBeVisible();
    await expect(page.getByLabel("Precio en pesos")).toHaveValue("1500.50");
  });

  await test.step("loads price, package and stock", async () => {
    await page.getByLabel("Precio en pesos").fill("1.500,50");
    await page.getByLabel("Peso del paquete (gramos)").fill("350");
    for (const side of ["Largo", "Ancho", "Alto"]) {
      await page.getByLabel(`${side} (milímetros)`).fill("120");
    }
    await page.getByRole("button", { name: "Guardar variante" }).click();
    await expect(page.getByText("Poner precio a cada variante")).toBeHidden();

    await page.getByLabel("Unidades a sumar").fill("5");
    await page.getByRole("button", { name: "Registrar movimiento" }).click();
    await expect(page.getByText("Stock: 5")).toBeVisible();
  });

  await test.step("shows a placeholder, takes photos and publishes", async () => {
    const files = [1, 2, 3].map((n) => ({
      name: `foto-${n}.png`,
      mimeType: "image/png",
      buffer: PHOTO,
    }));
    await expect(page.getByText("Sin foto")).toBeVisible();
    await page.getByLabel("Elegir fotos").setInputFiles(files);
    const photo = page.getByRole("img", { name: `Foto 3 de ${name}` });
    await expect(photo).toBeVisible();
    await expect
      .poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth))
      .toBe(40);

    await page.getByRole("button", { name: "Publicar" }).click();
    await expect(page.getByText("Estado: Publicado")).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("asks before removing a photo", async () => {
    await page.getByRole("button", { name: "Pasar a borrador" }).click();
    await expect(page.getByText("Estado: Borrador")).toBeVisible();
    await page.getByRole("button", { name: "Quitar foto 3" }).click();
    await expect(page.getByRole("dialog", { name: "¿Quitar la foto?" })).toBeVisible();
    await page.getByRole("button", { name: "Sí, quitar" }).click();
    await expect(page.getByRole("img", { name: `Foto 3 de ${name}` })).toBeHidden();
  });
});
