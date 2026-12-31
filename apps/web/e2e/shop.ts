import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { expect, type Page, test } from "@playwright/test";
import { createAccount, emailText } from "./helpers";

// Needs the example catalogue and the Talo sandbox credentials.
const REPOSITORY = path.resolve(__dirname, "../../..");
const SANDBOX = "https://sandbox-api.talo.com.ar";

/** From the environment, as in CI, or from the .env file of the repository. */
function talo(): Record<string, string | undefined> {
  const file = path.join(REPOSITORY, ".env");
  const lines = existsSync(file) ? readFileSync(file, "utf8").split(/\r?\n/) : [];
  const pairs = lines.filter((line) => line.startsWith("TALO_")).map((line) => line.split("="));
  const given = Object.entries(process.env).filter(([name, value]) => {
    return name.startsWith("TALO_") && value;
  });
  return {
    ...Object.fromEntries(pairs.map(([name, ...rest]) => [name, rest.join("=").trim()])),
    ...Object.fromEntries(given),
  };
}

/** Without credentials of the sandbox the store takes no orders. */
export const hasTalo = () => Boolean(talo().TALO_CLIENT_SECRET);

/** The transfer simulator of the sandbox. */
export async function transfer(page: Page, cvu: string, amount: number) {
  const values = talo();
  expect(values.TALO_API_BASE_URL).toContain(SANDBOX);
  const token = await page.request.post(`${SANDBOX}/users/${values.TALO_USER_ID}/tokens`, {
    data: { client_id: values.TALO_CLIENT_ID, client_secret: values.TALO_CLIENT_SECRET },
  });
  const sent = await page.request.post(`${SANDBOX}/cvu/${cvu}/faucet`, {
    headers: { Authorization: `Bearer ${(await token.json()).data.token}` },
    data: { amount },
  });
  expect(sent.ok()).toBe(true);
}

export async function signInAsAdmin(page: Page) {
  const stamp = `${Date.now()}-${test.info().testId.slice(-6)}`;
  const email = `ventas-${stamp}@example.com`;
  const password = `clave larga de prueba ${stamp}`;
  await createAccount(page, "Vera Ventas", email, password);
  const command = "compose --profile app exec -T api python -m scripts.grant_role";
  execFileSync("docker", [...command.split(" "), email, "admin"], { cwd: REPOSITORY });

  await page.goto("/backoffice/ingresar");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña").fill(password);
  await page.getByRole("button", { name: "Continuar" }).click();
  const text = await emailText(page, email, "Tu código para ingresar");
  await page.getByLabel("Código").fill(text.match(/\b\d{6}\b/)![0]);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByText("Ingresaste como Vera Ventas")).toBeVisible();
}

/** The journeys sell the example shoe: without this, running them often sells it out. */
export function restock() {
  const command = "compose --profile app exec -T api python -m scripts.restock_example_catalog";
  execFileSync("docker", command.split(" "), { cwd: REPOSITORY });
}

/** Sets the fee of the locality and returns what it had, to leave it as it was. */
export async function setFee(page: Page, fee: string, name: string): Promise<string> {
  await page.goto("/backoffice/localidades");
  const locality = page.locator("details").filter({ hasText: name });
  await locality.locator("summary").click();
  const field = locality.getByLabel(/^Costo de envío/);
  const before = await field.inputValue();
  await field.fill(fee);
  await locality.getByRole("button", { name: /^Guardar/ }).click();
  await expect(locality.getByRole("status")).toContainText("guardados");
  return before;
}

/**
 * From the cart to a confirmed payment, without an account. Returns the order's number
 * and leaves the buyer on the page of the order.
 */
export async function buyAndPay(buyer: Page, email: string, locality: string): Promise<string> {
  await buyer.goto("/productos/zapatilla-de-ejemplo");
  await buyer.getByRole("link", { name: "39", exact: true }).click();
  await buyer.getByRole("button", { name: "Agregar al carrito" }).click();
  await buyer.getByLabel("¿Dónde te lo llevamos?").selectOption({ label: locality });
  await buyer.getByRole("button", { name: "Ver entrega" }).click();
  await buyer.getByRole("link", { name: "Continuar la compra" }).click();
  await buyer.getByLabel("Nombre y apellido").fill("Comprador de Prueba");
  await buyer.getByLabel("Email").fill(email);
  await buyer.getByLabel("Teléfono").fill("2656 123456");
  await buyer.getByLabel("Calle o camino").fill("Camino de prueba");
  await buyer.getByLabel("Referencia para encontrarte").fill("Portón verde");
  await buyer.getByRole("button", { name: "Confirmar el pedido" }).click();
  await expect(buyer).toHaveURL(/\/pedido\//, { timeout: 30_000 });
  await payShownTransfer(buyer);
  const heading = await buyer.getByRole("heading", { level: 1 }).innerText();
  return heading.split(" ").at(-1)!;
}

/** Sends what the page of the order asks for, and waits for the confirmation. */
export async function payShownTransfer(buyer: Page) {
  const details = buyer.getByRole("region", { name: "Transferí para confirmar" });
  const cvu = (await details.locator("dd").nth(2).innerText()).trim();
  const amount = (await details.locator("dd").nth(0).innerText()).replace(/[^\d,]/g, "");
  await transfer(buyer, cvu, Number(amount.replace(",", ".")));
  await expect(async () => {
    await buyer.reload();
    await expect(buyer.getByText("Pago confirmado")).toBeVisible({ timeout: 2000 });
  }).toPass({ timeout: 60_000, intervals: [5000] });
}
