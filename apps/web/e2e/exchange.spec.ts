import { expect, test } from "@playwright/test";
import { emailText, expectAccessible } from "./helpers";
import { buyAndPay, hasTalo, restock, setFee, signInAsAdmin } from "./shop";

// Its own, so that no other journey changes its fee meanwhile.
const LOCALITY = "Los Molles";

test("a delivered purchase is changed for another size", async ({ browser, page }) => {
  test.skip(!hasTalo(), "needs the credentials of the Talo sandbox");
  test.setTimeout(150_000);
  await signInAsAdmin(page);
  restock();
  const before = await setFee(page, "2500", LOCALITY);
  const shop = await browser.newContext({ ...test.info().project.use });
  const buyer = await shop.newPage();
  const email = `talle-${Date.now()}@example.com`;

  try {
    const order = await buyAndPay(buyer, email, LOCALITY);

    await test.step("the order is delivered", async () => {
      await page.goto(`/backoffice/pedidos?q=${order}`);
      await page.getByRole("link", { name: order }).click();
      await page.getByRole("button", { name: `Marcar como preparado el ${order}` }).click();
      await page.getByRole("button", { name: `Sale a reparto el ${order}` }).click();
      await page.getByLabel("Quién lo recibe").fill("Comprador de Prueba");
      await page.getByLabel("Documento de quien recibe").fill("30123456");
      await page.getByRole("button", { name: `Entregar el ${order}` }).click();
      await expect(page.getByText(`Pedido ${order} · Entregado`)).toBeVisible();
    });

    await test.step("the team arranges the change", async () => {
      await page.getByText("Cambiar por otro talle o color").click();
      await expectAccessible(page);
      await page.getByRole("button", { name: "Coordinar el cambio" }).click();
      await expect(page.getByRole("region", { name: "Cambio" })).toContainText("Coordinado");
      await expectAccessible(page);
      await emailText(buyer, email, "pasamos el");
    });

    await test.step("whoever delivers makes the visit", async () => {
      await page.goto("/backoffice/reparto");
      const card = page.getByRole("listitem").filter({ hasText: order });
      await expectAccessible(page);
      await card.getByRole("button", { name: `Cambio hecho, pedido ${order}` }).click();
      await expect(card).toHaveCount(0);
    });

    await test.step("what came back is inspected", async () => {
      await page.goto("/backoffice/arrepentimientos");
      await expectAccessible(page);
      await page.getByRole("link", { name: `Pedido ${order}` }).click();
      await page.getByRole("button", { name: "Guardar la revisión" }).click();
      await expect(page.getByRole("region", { name: "Cambio" })).toContainText("Terminado");
      await expectAccessible(page);
    });

    await test.step("the customer sees the new size", async () => {
      await buyer.reload();
      await expect(buyer.getByRole("region", { name: "Cambio" })).toContainText("Terminado");
      await expectAccessible(buyer);
    });
  } finally {
    await setFee(page, before, LOCALITY);
    await shop.close();
  }
});
