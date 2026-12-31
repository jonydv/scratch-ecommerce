import { expect, test } from "@playwright/test";
import { emailText, expectAccessible } from "./helpers";
import { buyAndPay, hasTalo, restock, setFee, signInAsAdmin } from "./shop";

const LOCALITY = "Cerro de Oro";

test("a delivered purchase is taken back and refunded", async ({ browser, page }) => {
  test.skip(!hasTalo(), "needs the credentials of the Talo sandbox");
  test.setTimeout(150_000);
  await signInAsAdmin(page);
  restock();
  const before = await setFee(page, "2500", LOCALITY);
  const shop = await browser.newContext({ ...test.info().project.use });
  const buyer = await shop.newPage();
  const email = `arrepentida-${Date.now()}@example.com`;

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

    let procedure = "";
    await test.step("the customer asks from the button, without an account", async () => {
      await buyer.goto("/");
      await buyer.getByRole("link", { name: "Botón de arrepentimiento" }).click();
      await expectAccessible(buyer);
      await buyer.getByLabel("Número de pedido").fill(order);
      await buyer.getByLabel("Email de la compra").fill("otra@example.com");
      await buyer.getByRole("button", { name: "Arrepentirme de la compra" }).click();
      await expect(buyer.getByRole("alert").filter({ hasText: "No encontramos" })).toBeVisible();
      await buyer.getByLabel("Email de la compra").fill(email);
      await buyer.getByRole("button", { name: "Arrepentirme de la compra" }).click();
      const done = buyer.getByRole("status").filter({ hasText: "Tu trámite es el" });
      await expect(done).toBeVisible();
      procedure = (await done.innerText()).match(/trámite es el (\w{8})/)![1];
      await expectAccessible(buyer);
      await emailText(buyer, email, "Recibimos tu arrepentimiento");
      await emailText(buyer, email, "pasamos a retirar");
    });

    await test.step("whoever delivers picks it up", async () => {
      await page.goto("/backoffice/reparto");
      const card = page.getByRole("listitem").filter({ hasText: procedure });
      await expectAccessible(page);
      await card.getByRole("button", { name: `Retirado: trámite ${procedure}` }).click();
      await expect(card).toHaveCount(0);
    });

    await test.step("it is inspected and the refund is written down", async () => {
      await page.goto("/backoffice/arrepentimientos");
      await expectAccessible(page);
      await page.getByRole("link", { name: procedure }).click();
      await expectAccessible(page);
      await page.getByRole("button", { name: "Guardar la revisión" }).click();
      await page.getByText(/^Devolver .* por Talo$/).click();
      await expectAccessible(page);
      await page.getByRole("button", { name: `Confirmar la devolución ${procedure}` }).click();
      // Talo may take a moment: entering again asks it.
      await expect(async () => {
        await page.reload();
        const done = page.getByText(`Trámite ${procedure} · Reembolsado`);
        await expect(done).toBeVisible({ timeout: 2000 });
      }).toPass({ timeout: 30_000 });
      await expectAccessible(page);
    });

    await test.step("the customer sees it finished", async () => {
      await emailText(buyer, email, "te devolvimos el dinero");
      const link = (await emailText(buyer, email, "te devolvimos el dinero")).match(
        /https?:\/\/\S+/,
      )![0];
      await buyer.goto(link);
      await expect(buyer.getByText("Te devolvimos el dinero.")).toBeVisible();
      await expectAccessible(buyer);
    });
  } finally {
    await setFee(page, before, LOCALITY);
    await shop.close();
  }
});
