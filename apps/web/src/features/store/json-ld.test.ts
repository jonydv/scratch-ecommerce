import { expect, it } from "vitest";
import { productJsonLd } from "./json-ld";

it("cannot be used to end its script element", () => {
  const product = {
    name: "</script><script>alert(1)</script>",
    description: "",
    description_text: "",
    brand: "",
    variants: [
      {
        id: "1",
        option_values: {},
        original_price_cents: null,
        price_cents: 150_050,
        available: false,
      },
    ],
  } as unknown as Parameters<typeof productJsonLd>[0];

  const json = productJsonLd(product);

  expect(json).not.toContain("<");
  expect(JSON.parse(json).offers[0]).toMatchObject({ price: "1500.50", priceCurrency: "ARS" });
});
