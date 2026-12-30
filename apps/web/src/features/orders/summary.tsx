import { useTranslations } from "next-intl";
import { Price } from "@/components/ui/price";
import { variantName } from "@/features/store/variants";

type Line = {
  product_name: string;
  option_values: Record<string, string>;
  quantity: number;
  total_cents: number;
};

type Props = {
  lines: Line[];
  subtotal: number;
  shipping: number;
};

/** What is being bought and what it costs, the same before and after ordering. */
export function OrderSummary({ lines, subtotal, shipping }: Props) {
  const t = useTranslations("orders.summary");

  return (
    <div className="flex flex-col gap-2">
      <ul className="flex flex-col divide-y divide-divider">
        {lines.map((line) => {
          const name = [line.product_name, variantName(line.option_values)]
            .filter(Boolean)
            .join(", ");
          return (
            <li key={name} className="flex justify-between gap-4 py-2">
              <span>
                {line.quantity} × {name}
              </span>
              <Price cents={line.total_cents} />
            </li>
          );
        })}
      </ul>
      <dl className="grid grid-cols-2 gap-1">
        <dt>{t("subtotal")}</dt>
        <dd className="text-right">
          <Price cents={subtotal} />
        </dd>
        <dt>{t("shipping")}</dt>
        <dd className="text-right">{shipping ? <Price cents={shipping} /> : t("free")}</dd>
        <dt className="font-display text-xl font-bold">{t("total")}</dt>
        <dd className="text-right font-display text-xl font-bold">
          <Price cents={subtotal + shipping} />
        </dd>
      </dl>
    </div>
  );
}
