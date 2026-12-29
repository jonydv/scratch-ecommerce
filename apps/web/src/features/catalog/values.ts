/** Turns what a person types into what the API expects. */

const CENTS_PER_PESO = 100;
// "1500", "1.500" or "1.500,50". A dot is only a thousands separator, as written in Argentina.
const PESOS = /^(\d{1,3}(\.\d{3})+|\d+)(,\d{1,2})?$/;
const INTEGER = /^-?\d{1,9}$/;

/** Undefined when the text is not an amount. */
export function parsePesos(text: string): number | undefined {
  const value = text.trim();
  if (!PESOS.test(value)) return undefined;
  const cents = Math.round(Number(value.replaceAll(".", "").replace(",", ".")) * CENTS_PER_PESO);
  return cents > 0 ? cents : undefined;
}

/** The amount as it would be typed, to fill a form. */
export function formatPesosInput(cents: number): string {
  const whole = Math.trunc(cents / CENTS_PER_PESO);
  const rest = cents % CENTS_PER_PESO;
  return rest ? `${whole},${String(rest).padStart(2, "0")}` : String(whole);
}

export function parseInteger(text: string): number | undefined {
  const value = text.trim();
  return INTEGER.test(value) ? Number(value) : undefined;
}

/** "S, M, L" as separate values, without the empty ones. */
export function parseList(text: string): string[] {
  return text
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);
}
