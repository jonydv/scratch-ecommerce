import { getTranslations } from "next-intl/server";
import { buttonVariants } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { formatDay } from "@/features/orders/format";
import { mapLink } from "@/features/orders/map-link";
import { requireStaff } from "@/features/staff/current";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { variantName } from "@/features/store/variants";
import type { components } from "@/lib/api/schema";
import {
  CancelExchangeForm,
  ExchangeInspectionForm,
  StartExchangeForm,
  VisitForms,
} from "./exchange-forms";

type Exchange = components["schemas"]["StaffExchangeOut"];

async function What({ exchange }: { exchange: Exchange }) {
  const t = await getTranslations("returns.exchange");
  return (
    <p>
      {t("summary", {
        quantity: exchange.quantity,
        product: exchange.product_name,
        old: variantName(exchange.old_option_values),
        new: variantName(exchange.new_option_values),
      })}
    </p>
  );
}

/** Inside an order: its exchange, or the way to start one. */
export async function OrderExchange({
  orderId,
  permissions,
}: {
  orderId: string;
  permissions: string[];
}) {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/orders/{order_id}/exchange", {
    params: { path: { order_id: orderId } },
  });
  if (!data || (!data.exchange && !data.lines.length)) return null;
  const t = await getTranslations("returns.exchange");
  const can = (permission: string) => permissions.includes(permission);
  const { exchange } = data;

  return (
    <section
      aria-labelledby="exchange"
      className="flex flex-col items-start gap-3 rounded-lg border border-divider bg-card p-4"
    >
      <h2 id="exchange" className="text-xl font-bold">
        {t("section")}
      </h2>
      {exchange && (
        <>
          <p className="font-semibold">{t(`status.${exchange.status}`)}</p>
          <What exchange={exchange} />
          {exchange.damaged && <p>{t("damagedNote", { note: exchange.inspection_note })}</p>}
          {exchange.closing_note && <p>{t("cancelledNote", { note: exchange.closing_note })}</p>}
          {exchange.status === "scheduled" && (
            <>
              {exchange.visit_date && (
                <p>{t("visitOn", { date: formatDay(exchange.visit_date) })}</p>
              )}
              {can("deliver_orders") && (
                <VisitForms exchangeId={exchange.id} order={exchange.order_number} />
              )}
              {can("manage_orders") && <CancelExchangeForm exchangeId={exchange.id} />}
            </>
          )}
          {exchange.status === "handed_over" && can("prepare_orders") && (
            <ExchangeInspectionForm exchangeId={exchange.id} />
          )}
        </>
      )}
      {data.lines.length > 0 && <StartExchangeForm orderId={orderId} lines={data.lines} />}
    </section>
  );
}

/** Next to the arrepentimientos: every exchange, the open ones first. */
export async function ExchangeList() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/exchanges");
  if (!data?.length) return null;
  const t = await getTranslations("returns.exchange");

  return (
    <section aria-labelledby="exchanges" className="flex flex-col gap-3">
      <h2 id="exchanges" className="text-xl font-bold">
        {t("list")}
      </h2>
      <ul className="divide-y divide-divider">
        {data.map((exchange) => (
          <li key={exchange.id} className="flex flex-col gap-1 py-3">
            <p>
              <TextLink href={STAFF_ROUTES.order(exchange.order_id)} prefetch={false}>
                {t("order", { number: exchange.order_number })}
              </TextLink>{" "}
              · {exchange.full_name}
            </p>
            <What exchange={exchange} />
            <p className="font-semibold">{t(`status.${exchange.status}`)}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** In the delivery route: what to take and what to bring back. */
export async function ExchangeVisits() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/exchange-visits");
  if (!data?.length) return null;
  const t = await getTranslations();

  return (
    <section aria-labelledby="visits" className="flex flex-col gap-3">
      <h2 id="visits" className="text-xl font-bold">
        {t("returns.exchange.visits")}
      </h2>
      <ul className="flex flex-col gap-3">
        {data.map((visit) => (
          <li
            key={visit.id}
            className="flex break-inside-avoid flex-col gap-3 rounded-lg border border-divider bg-card p-4"
          >
            <p className="text-sm font-medium text-text-muted">{visit.locality_name}</p>
            <h3 className="text-lg font-bold">
              {visit.full_name} · {visit.order_number}
            </h3>
            {visit.visit_date && <p className="font-semibold">{formatDay(visit.visit_date)}</p>}
            <What exchange={visit} />
            <p>
              {[visit.street, visit.street_number].filter(Boolean).join(" ")}. {visit.reference}
            </p>
            <p>{visit.phone}</p>
            <div className="flex flex-wrap gap-2 print:hidden">
              <a href={`tel:${visit.phone}`} className={buttonVariants({ variant: "secondary" })}>
                {t("orders.fulfilment.call")}
                <span className="sr-only"> {visit.full_name}</span>
              </a>
              <a
                href={mapLink(visit)}
                target="_blank"
                rel="noreferrer"
                className={buttonVariants({ variant: "secondary" })}
              >
                {t("orders.staff.directions")}
                <span className="sr-only"> {visit.full_name}</span>
              </a>
            </div>
            <div className="flex flex-col items-start gap-3 print:hidden">
              <VisitForms exchangeId={visit.id} order={visit.order_number} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
