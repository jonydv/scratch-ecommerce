import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import path from "node:path";
import { devices, expect, type Locator, type Page, test } from "@playwright/test";
import { createAccount, emailText, expectAccessible } from "./helpers";

const REPOSITORY = path.resolve(__dirname, "../../..");
// A 40 x 30 red picture.
const PHOTO = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAACgAAAAeCAIAAADRv8uKAAAAQUlEQVR4nO3QwQ0AMAyDwJT9d07fXoB8zAIn8XZu4sidwlp4VFZYC4/KCmvhUVlhLTwqK6yFR2WFtfCorLDW2eoP10YBO0pqtFEAAAAASUVORK5CYII=",
  "base64",
);

/** A file dragged from outside the page and let go over an element. */
async function drop(page: Page, over: Locator, file: string) {
  await over.scrollIntoViewIfNeeded();
  const box = (await over.boundingBox())!;
  const session = await page.context().newCDPSession(page);
  const event = {
    x: box.x + box.width / 2,
    y: box.y + box.height / 2,
    data: { items: [], files: [file], dragOperationsMask: 1 },
  };
  for (const type of ["dragEnter", "dragOver", "drop"] as const) {
    await session.send("Input.dispatchDragEvent", { type, ...event });
  }
}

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

test("the team loads a product and publishes it", async ({ browser, page }) => {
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
    // Dropped by the browser itself, as when it comes from a folder.
    const file = test.info().outputPath("categoria.png");
    writeFileSync(file, PHOTO);
    await drop(page, row.getByLabel(`Elegir foto para ${category}`), file);
    await expect(row.getByRole("button", { name: `Quitar foto de ${category}` })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("orders the categories by dragging, with a mouse", async () => {
    const other = `Living ${stamp}`;
    await page.getByLabel("Nombre de la categor\u00eda").fill(other);
    await page.getByRole("button", { name: "Crear categor\u00eda" }).click();
    await expect(page.getByRole("listitem").filter({ hasText: other })).toBeVisible();

    const desk = await browser.newContext({
      ...devices["Desktop Chrome"],
      baseURL: test.info().project.use.baseURL,
      storageState: await page.context().storageState(),
    });
    const screen = await desk.newPage();
    await screen.goto("/backoffice/categorias");
    const rows = screen.getByRole("listitem").filter({ hasText: String(stamp) });
    await expect(rows.first()).toContainText(category);
    await rows.nth(1).locator("[data-handle]").dragTo(rows.first());
    await expect(rows.first()).toContainText(other);
    await screen.reload();
    await expect(rows.first()).toContainText(other);
    await expectAccessible(screen);
    await desk.close();
  });

  await test.step("creates the product", async () => {
    await page.goto("/backoffice/productos/nuevo");
    await page.getByLabel("Nombre").fill(name);
    await page.getByLabel("Categoría").selectOption({ label: category });
    await page.getByLabel("Descripción").fill("Cerámica esmaltada.");
    await page.getByLabel("Descripción").press("ControlOrMeta+a");
    await page.getByRole("button", { name: "Negrita" }).first().click();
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

  await test.step("shows the format in the store", async () => {
    const backoffice = page.url();
    await page.goto(`/productos?q=${encodeURIComponent(name)}`);
    await page.getByRole("link", { name }).click();
    await expect(page.locator("strong", { hasText: "Cerámica esmaltada." })).toBeVisible();
    await expectAccessible(page);
    await page.goto(backoffice);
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
