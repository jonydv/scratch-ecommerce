import { useTranslations } from "next-intl";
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

type Props = { cents: number; originalCents?: number | null; className?: string };

/** The only component that shows amounts. A screen reader hears which price is which. */
export function Price({ cents, originalCents, className }: Props) {
  const t = useTranslations("ui.price");

  if (!originalCents) return <span className={className}>{formatPrice(cents)}</span>;
  return (
    <span className={className}>
      <span className="sr-only">{t("before")} </span>
      <s className="pr-2 text-sm font-normal text-text-muted">{formatPrice(originalCents)}</s>
      <span className="sr-only">{t("now")} </span>
      <span className="text-sale">{formatPrice(cents)}</span>
    </span>
  );
}
