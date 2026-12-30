import { describe, expect, it } from "vitest";
import { selectedVariant, variantFor } from "./variants";

function variant(id: string, Talle: string, Color: string, available = true) {
  return {
    id,
    option_values: { Talle, Color },
    original_price_cents: null,
    price_cents: 100,
    available,
  };
}

const variants = [
  variant("s-black", "S", "Negro", false),
  variant("s-white", "S", "Blanco"),
  variant("m-black", "M", "Negro"),
  variant("m-white", "M", "Blanco"),
  variant("l-black", "L", "Negro", false),
];

describe("selectedVariant", () => {
  it("takes the one asked for, even without stock", () => {
    expect(selectedVariant(variants, "s-black")?.id).toBe("s-black");
  });

  it("otherwise takes the first that can be bought", () => {
    expect(selectedVariant(variants, "unknown")?.id).toBe("s-white");
  });
});

describe("variantFor", () => {
  it("keeps the other choices", () => {
    expect(variantFor(variants, variants[1], "Talle", "M")?.id).toBe("m-white");
  });

  it("changes them when that combination cannot be bought", () => {
    expect(variantFor(variants, variants[2], "Talle", "S")?.id).toBe("s-white");
  });

  it("finds nothing for a value without stock", () => {
    expect(variantFor(variants, variants[1], "Talle", "L")).toBeUndefined();
  });
});
