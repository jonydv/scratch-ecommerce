import { LOCALE } from "@/i18n/config";

const CENTS_PER_PESO = 100;

/** Cents are shown only when there are some. */
export function formatPrice(cents: number): string {
  return new Intl.NumberFormat(LOCALE, {
    style: "currency",
    currency: "ARS",
    minimumFractionDigits: cents % CENTS_PER_PESO ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(cents / CENTS_PER_PESO);
}

/** The only component that shows amounts. */
export function Price({ cents, className }: { cents: number; className?: string }) {
  return <span className={className}>{formatPrice(cents)}</span>;
}
