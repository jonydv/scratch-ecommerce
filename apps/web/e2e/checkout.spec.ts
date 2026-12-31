import { expect, test } from "@playwright/test";
import { createAccount, emailText, expectAccessible } from "./helpers";
import { payShownTransfer, hasTalo, restock, setFee, signInAsAdmin } from "./shop";

test("a visitor buys by transfer without an account", async ({ browser, page }) => {
  test.skip(!hasTalo(), "needs the credentials of the Talo sandbox");
  test.setTimeout(120_000);
  await signInAsAdmin(page);
  restock();
  const before = await setFee(page, "2500", "Carpintería");
  const shop = await browser.newContext({ ...test.info().project.use });
  const buyer = await shop.newPage();
  // Tests do not load the tiles of OpenStreetMap: its usage policy is for people.
  await shop.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  const email = `compradora-${Date.now()}@example.com`;

  try {
    await test.step("goes from the cart to the checkout", async () => {
      await buyer.goto("/productos/zapatilla-de-ejemplo");
      await buyer.getByRole("link", { name: "39", exact: true }).click();
      await buyer.getByRole("button", { name: "Agregar al carrito" }).click();
      await buyer.getByLabel("¿Dónde te lo llevamos?").selectOption({ label: "Carpintería" });
      await buyer.getByRole("button", { name: "Ver entrega" }).click();
      await buyer.getByRole("link", { name: "Continuar la compra" }).click();
      await expectAccessible(buyer);
    });

    await test.step("fills in who and where, and orders", async () => {
      await buyer.getByLabel("Nombre y apellido").fill("Comprador de Prueba");
      await buyer.getByLabel("Email").fill(email);
      await buyer.getByLabel("Teléfono").fill("2656 123456");
      await buyer.getByLabel("Calle o camino").fill("Camino de prueba");
      await buyer.getByLabel("Referencia para encontrarte").fill("Portón verde");
      await buyer.getByRole("button", { name: "Marcar en el mapa" }).click();
      await expect(
        buyer.getByRole("region", { name: "Mapa para marcar la entrega" }),
      ).toBeVisible();
      await buyer.getByRole("button", { name: "Poner el punto en el centro del mapa" }).click();
      await expect(buyer.getByText("Punto marcado en el mapa.")).toBeVisible();
      await expectAccessible(buyer);
      await buyer.getByRole("button", { name: "Confirmar el pedido" }).click();
      // Talo is asked for the account before answering.
      await expect(buyer).toHaveURL(/\/pedido\//, { timeout: 30_000 });
      await expect(buyer.getByText("Esperando tu pago")).toBeVisible();
      await expectAccessible(buyer);
    });

    await test.step("transfers in the sandbox and sees it confirmed", async () => {
      await emailText(buyer, email, "falta la transferencia");
      await payShownTransfer(buyer);
      await emailText(buyer, email, "Confirmamos el pago");
      await expectAccessible(buyer);
    });

    const heading = await buyer.getByRole("heading", { level: 1 }).innerText();
    const number = heading.split(" ").at(-1)!;

    await test.step("whoever prepares finds it and packs it", async () => {
      await page.goto("/backoffice/pedidos?ver=to_prepare");
      await expectAccessible(page);
      await page.getByLabel("Número o nombre").fill(number);
      await page.getByRole("button", { name: "Buscar" }).click();
      await expect(page.getByRole("row")).toHaveCount(2);
      await page.getByRole("link", { name: number }).click();
      await expect(page.getByText("El cliente marcó el punto en el mapa.")).toBeVisible();
      const directions = page.getByRole("link", { name: "Cómo llegar" });
      await expect(directions).toHaveAttribute("href", /query=-32\.\d+%2C-64\.\d+/);
      await page.getByRole("button", { name: `Marcar como preparado el ${number}` }).click();
      await expect(page.getByText(`Pedido ${number} · Preparado`)).toBeVisible();
      await expectAccessible(page);
    });

    await test.step("whoever delivers takes it out and hands it over", async () => {
      await page.goto("/backoffice/reparto");
      await expectAccessible(page);
      const card = page.getByRole("listitem").filter({ hasText: number });
      await card.getByRole("button", { name: `Sale a reparto el ${number}` }).click();
      await card.getByLabel("Quién lo recibe").fill("Comprador de Prueba");
      await card.getByLabel("Documento de quien recibe").fill("30123456");
      await expectAccessible(page);
      await card.getByRole("button", { name: `Entregar el ${number}` }).click();
      await expect(card).toHaveCount(0);
      await emailText(buyer, email, "está en camino");
      await emailText(buyer, email, "Entregamos tu pedido");
      await buyer.reload();
      await expect(buyer.getByText("Pedido entregado")).toBeVisible();
      await expectAccessible(buyer);
    });

    await test.step("an account is offered the address it saved, with its point", async () => {
      const home = await browser.newContext({
        ...test.info().project.use,
        geolocation: { latitude: -32.44, longitude: -65.01 },
        permissions: ["geolocation"],
      });
      await home.route("https://tile.openstreetmap.org/**", (route) => route.abort());
      const owner = await home.newPage();
      const account = `vecina-${Date.now()}@example.com`;
      const password = `clave larga de prueba ${Date.now()}`;
      await createAccount(owner, "Vera Vecina", account, password);
      await owner.goto("/ingresar");
      await owner.getByLabel("Email").fill(account);
      await owner.getByLabel("Contraseña").fill(password);
      await owner.getByRole("button", { name: "Ingresar" }).click();

      await owner.getByRole("link", { name: "Mis direcciones" }).click();
      await owner.getByLabel("Localidad").selectOption({ label: "Carpintería" });
      await owner.getByLabel("Calle o camino").fill("Los Molles");
      await owner.getByLabel("Cómo encontrar la casa").fill("Portón azul");
      await owner.getByLabel("Teléfono").fill("2656 654321");
      await owner.getByRole("button", { name: "Usar mi ubicación" }).click();
      await expect(owner.getByText("Punto marcado en el mapa.")).toBeVisible();
      await expectAccessible(owner);
      await owner.getByRole("button", { name: "Guardar dirección" }).click();
      await expect(owner.getByText("Con punto en el mapa")).toBeVisible();

      await owner.goto("/productos/zapatilla-de-ejemplo");
      await owner.getByRole("link", { name: "40", exact: true }).click();
      await owner.getByRole("button", { name: "Agregar al carrito" }).click();
      await owner.getByLabel("¿Dónde te lo llevamos?").selectOption({ label: "Carpintería" });
      await owner.getByRole("button", { name: "Ver entrega" }).click();
      await owner.getByRole("link", { name: "Continuar la compra" }).click();
      await expect(owner.getByRole("radio", { name: "Los Molles" })).toBeChecked();
      await expect(owner.getByLabel("Calle o camino")).toHaveValue("Los Molles");
      await expect(owner.getByText("Punto marcado en el mapa.")).toBeVisible();
      await expectAccessible(owner);
      await owner.getByRole("radio", { name: "Otra dirección" }).click();
      await expect(owner.getByLabel("Calle o camino")).toHaveValue("");
      await expect(owner.getByText("Punto marcado en el mapa.")).toBeHidden();
      await expect(owner.getByRole("checkbox", { name: /Guardar esta dirección/ })).toBeVisible();
      await home.close();
    });
  } finally {
    await setFee(page, before, "Carpintería");
    await shop.close();
  }
});
