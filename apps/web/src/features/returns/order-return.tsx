"use client";

import { useTranslations } from "next-intl";
import { formatPrice } from "@/components/ui/price";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { formatDay } from "@/features/orders/format";
import { variantName } from "@/features/store/variants";
import type { components } from "@/lib/api/schema";
import { requestOrderReturnAction } from "./actions";

type Props = components["schemas"]["OrderReturnOut"] & { orderId: string; token: string };

/** On the order page: how the procedure is going, or the way to open one. */
export function OrderReturn({ exchange, ...props }: Props) {
  return (
    <>
      {exchange && <Exchange exchange={exchange} />}
      <Return {...props} />
    </>
  );
}

function Exchange({ exchange }: { exchange: NonNullable<Props["exchange"]> }) {
  const t = useTranslations("returns.exchange");

  return (
    <section
      aria-labelledby="exchange"
      className="flex flex-col gap-2 rounded-lg border border-divider bg-card p-4"
    >
      <h2 id="exchange" className="text-xl font-bold">
        {t("section")}
      </h2>
      <p className="font-semibold">{t(`status.${exchange.status}`)}</p>
      <p>
        {t("summary", {
          quantity: exchange.quantity,
          product: exchange.product_name,
          old: variantName(exchange.old_option_values),
          new: variantName(exchange.new_option_values),
        })}
      </p>
      {exchange.status === "scheduled" && exchange.visit_date && (
        <p>{t("visitOn", { date: formatDay(exchange.visit_date) })}</p>
      )}
    </section>
  );
}

function Return({ orderId, token, request, can_request: canRequest }: Omit<Props, "exchange">) {
  const t = useTranslations("returns");

  if (request) {
    return (
      <section
        aria-labelledby="return"
        className="flex flex-col gap-2 rounded-lg border border-divider bg-card p-4"
      >
        <h2 id="return" className="text-xl font-bold">
          {t("section")}
        </h2>
        <p className="font-semibold">{t("number", { number: request.number })}</p>
        <p>{t(`status.${request.status}`)}</p>
        {request.status === "approved" && request.pickup_date && (
          <p>{t("pickup", { date: formatDay(request.pickup_date) })}</p>
        )}
        {request.refunded_cents !== null && (
          <p>{t("refunded", { amount: formatPrice(request.refunded_cents) })}</p>
        )}
      </section>
    );
  }
  if (!canRequest) return null;

  return (
    <details>
      <summary className="min-h-control cursor-pointer py-3 font-medium">{t("fromOrder")}</summary>
      <div className="flex flex-col gap-4">
        <p className="text-sm text-text-muted">{t("intro")}</p>
        <CatalogForm
          action={requestOrderReturnAction}
          submit={t("submit")}
          ids={{ orderId, token }}
        >
          {() => (
            <div className="w-full">
              <TextareaField label={t("reason")} name="reason" rows={2} maxLength={300} />
            </div>
          )}
        </CatalogForm>
      </div>
    </details>
  );
}
