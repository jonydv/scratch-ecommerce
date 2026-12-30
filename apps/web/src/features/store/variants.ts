import type { StoreVariant } from "./data";

export function variantName(values: Record<string, string>): string {
  return Object.values(values).join(" / ");
}

/** The one asked for in the address, or else the first that can be bought. */
export function selectedVariant(variants: StoreVariant[], id?: string): StoreVariant | undefined {
  return (
    variants.find((variant) => variant.id === id) ??
    variants.find((variant) => variant.available) ??
    variants[0]
  );
}

/**
 * The variant that choosing a value leads to: the one that keeps the other choices,
 * or else any with that value. Undefined when none with it can be bought.
 */
export function variantFor(
  variants: StoreVariant[],
  current: StoreVariant,
  option: string,
  value: string,
): StoreVariant | undefined {
  const buyable = variants.filter((v) => v.available && v.option_values[option] === value);
  const keeps = (variant: StoreVariant) =>
    Object.entries(current.option_values).every(
      ([name, chosen]) => name === option || variant.option_values[name] === chosen,
    );
  return buyable.find(keeps) ?? buyable[0];
}
