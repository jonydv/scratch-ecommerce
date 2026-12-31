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
  const previous = (await body.innerText()).trim();
  test.skip(previous !== "", "The contact page already has a text written by someone");

  await body.fill("Texto de prueba.");
  await contact.getByRole("checkbox", { name: "Publicada" }).click();
  await contact.getByRole("button", { name: "Guardar Contacto" }).click();
  await expect(contact.getByRole("status")).toContainText("guardados");

  await page.getByLabel("Texto del aviso").fill(notice);
  await page.getByRole("button", { name: "Guardar aviso" }).click();
  // Leaving the page before the answer would cut the request short.
  // The loading indicator is a status too, so the words are what counts.
  await expect(
    page.locator("form").filter({ hasText: "Texto del aviso" }).getByRole("status"),
  ).toContainText("guardados");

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

// A 40 x 30 red picture.
const PICTURE = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAACgAAAAeCAIAAADRv8uKAAAAQUlEQVR4nO3QwQ0AMAyDwJT9d07fXoB8zAIn8XZu4sidwlp4VFZYC4/KCmvhUVlhLTwqK6yFR2WFtfCorLDW2eoP10YBO0pqtFEAAAAASUVORK5CYII=",
  "base64",
);

test("the team puts a banner on the home and takes it out", async ({ page }) => {
  await signInAsAdmin(page);
  const title = `Banner ${Date.now()}`;

  await page.goto("/backoffice/banners");
  test.skip(
    (await page.getByRole("button", { name: /^Quitar / }).count()) >= 3,
    "There is no room for another banner",
  );
  await page.getByLabel("Imagen para computadora").setInputFiles({
    name: "banner.png",
    mimeType: "image/png",
    buffer: PICTURE,
  });
  await page.getByLabel("Título").fill(title);
  await page.getByLabel("Texto del botón").fill("Ver productos");
  await page.getByLabel("Adónde lleva").fill("/productos");
  await page.getByLabel("Qué se ve en la imagen").fill("Un rectángulo rojo");
  await page.getByRole("button", { name: "Agregar banner" }).click();
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await expectAccessible(page);

  await page.goto("/");
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await expectAccessible(page);

  await page.goto("/backoffice/banners");
  await page.getByRole("button", { name: `Quitar ${title}` }).click();
  await page.getByRole("button", { name: "Sí, quitar" }).click();
  await expect(page.getByRole("heading", { name: title })).toBeHidden();
});
