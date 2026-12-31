import { expect, test } from "@playwright/test";
import { expectAccessible } from "./helpers";

// Needs the example catalogue: scripts.seed_example_catalog.
test("a visitor finds a product and puts it in the cart", async ({ page }) => {
  await test.step("searches without accents", async () => {
    await page.goto("/productos");
    await page.getByLabel("Buscar productos").fill("zapatilla de ejemplo");
    await page.getByRole("button", { name: "Buscar" }).click();
    await expect(page.getByRole("link", { name: /Zapatilla de ejemplo/ })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("sorts and filters without losing the search", async () => {
    await page.getByLabel("Ordenar por").selectOption("price_asc");
    await page.getByLabel("Solo con stock").check();
    await page.getByRole("button", { name: "Aplicar" }).click();
    await expect(page).toHaveURL(/q=zapatilla.*orden=price_asc&stock=1/);
    await expect(page.getByRole("link", { name: /Zapatilla de ejemplo/ })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("chooses a size", async () => {
    await page.getByRole("link", { name: /Zapatilla de ejemplo/ }).click();
    await expect(page.getByRole("heading", { name: "Zapatilla de ejemplo" })).toBeVisible();
    await page.getByRole("link", { name: "39", exact: true }).click();
    await expect(page.getByRole("link", { name: "39", exact: true })).toHaveAttribute(
      "aria-current",
      "true",
    );
    await expect(page).toHaveTitle(/Zapatilla de ejemplo/);
    await expectAccessible(page);
  });

  await test.step("says where it goes, from the product", async () => {
    await page.getByLabel("Localidad", { exact: true }).selectOption({ label: "Carpintería" });
    await page.getByRole("button", { name: "Guardar" }).click();
    await expect(page.getByRole("heading", { name: "Entregar en Carpintería" })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("adds it and changes the quantity", async () => {
    await page.getByRole("button", { name: "Agregar al carrito" }).click();
    await expect(page).toHaveURL(/\/carrito$/);
    await expect(page.getByRole("link", { name: "Zapatilla de ejemplo, 39" })).toBeVisible();
    await page.getByLabel("Cantidad").fill("2");
    await page.getByRole("button", { name: /^Actualizar/ }).click();
    await expect(page.getByLabel("Cantidad")).toHaveValue("2");
    await expect(page.getByText(/90\.000/).first()).toBeVisible();
  });

  await test.step("sees when it would arrive", async () => {
    // Chosen on the product page.
    await expect(page.getByLabel("¿Dónde te lo llevamos?").locator("option:checked")).toHaveText(
      "Carpintería",
    );
    await expect(page.getByRole("status").filter({ hasText: "Próxima entrega" })).toBeVisible();
    await expectAccessible(page);
  });

  await test.step("takes it out", async () => {
    await page.getByRole("button", { name: /^Quitar/ }).click();
    await expect(page.getByText("Tu carrito está vacío.")).toBeVisible();
  });
});
