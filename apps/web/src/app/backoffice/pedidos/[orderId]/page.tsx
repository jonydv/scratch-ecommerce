import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { formatPrice } from "@/components/ui/price";
import { pointOf } from "@/features/location/point";
import { ConfirmOrderForm } from "@/features/orders/confirm-form";
import { formatDay, formatMoment } from "@/features/orders/format";
import { mapLink } from "@/features/orders/map-link";
import { NextStep } from "@/features/orders/next-step";
import { OrderSummary } from "@/features/orders/summary";
import { OrderExchange } from "@/features/returns/exchange";
import { Procedure } from "@/features/returns/procedure";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { variantName } from "@/features/store/variants";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("orders.staff"))("one") };
}

type Props = PageProps<"/backoffice/pedidos/[orderId]">;

async function Order({ params }: Pick<Props, "params">) {
  const { staff, client } = await requireStaff();
  const { orderId } = await params;
  const { data, response } = await client.GET("/api/v1/staff/orders/{order_id}", {
    params: { path: { order_id: orderId } },
  });
  const t = await getTranslations("orders");
  if (response.status === 404 || response.status === 422) notFound();
  if (!data) return <Alert variant="danger" title={t("staff.unavailable")} />;
  const permissions = staff.permissions as string[];
  const { subtotal_cents: subtotal, shipping_cents: shipping, payment } = data;
  const lines = data.items.flatMap((item) =>
    item.total_cents === null ? [] : [{ ...item, total_cents: item.total_cents }],
  );

  return (
    <>
      <TextLink href={STAFF_ROUTES.orders} prefetch={false}>
        {t("staff.back")}
      </TextLink>
      <p className="font-display text-2xl font-bold">
        {t("page.number", { number: data.number })} · {t(`staff.status.${data.status}`)}
      </p>
      {data.needs_review && payment && data.total_cents !== null && (
        <>
          <Alert
            variant="warning"
            title={
              data.status === "cancelled"
                ? t("staff.toReturn", { received: formatPrice(payment.received_cents) })
                : t("staff.received", {
                    received: formatPrice(payment.received_cents),
                    total: formatPrice(data.total_cents),
                  })
            }
          />
          {data.status !== "cancelled" && permissions.includes("manage_orders") && (
            <ConfirmOrderForm orderId={data.id} />
          )}
        </>
      )}
      <div className="flex flex-col items-start gap-3">
        <NextStep
          order={data}
          prepare={permissions.includes("prepare_orders")}
          deliver={permissions.includes("deliver_orders")}
        />
      </div>
      {data.withdrawn && <Procedure orderId={data.id} permissions={permissions} />}
      <OrderExchange orderId={data.id} permissions={permissions} />
      <section aria-labelledby="history" className="flex flex-col gap-2">
        <h2 id="history" className="text-xl font-bold">
          {t("staff.history")}
        </h2>
        <ol className="flex flex-col gap-3 border-l-2 border-border pl-4">
          {data.history.map((entry) => (
            <li key={entry.created_at}>
              <span className="font-semibold">{t(`staff.status.${entry.status}`)}</span>
              <span className="block text-sm text-text-muted">
                {formatMoment(entry.created_at)} ·{" "}
                {entry.by_staff ? t("staff.byStaff") : t("staff.bySystem")}
              </span>
              {entry.reason && <span className="block">{entry.reason}</span>}
            </li>
          ))}
        </ol>
      </section>
      <section aria-labelledby="customer" className="flex flex-col gap-2">
        <h2 id="customer" className="text-xl font-bold">
          {t("staff.customer")}
        </h2>
        <p>
          {data.full_name}
          <span className="block">
            <TextLink href={`tel:${data.phone}`}>{data.phone}</TextLink>
          </span>
          <span className="block break-all">{data.email}</span>
        </p>
        <p>
          {[data.street, data.street_number].filter(Boolean).join(" ")}, {data.locality_name}.{" "}
          {data.reference}
        </p>
        <p>
          {formatDay(data.delivery_date)}
          {data.available_until &&
            ` · ${t("staff.availableUntil", { date: formatDay(data.available_until) })}`}
        </p>
        <TextLink href={mapLink(data)} target="_blank" rel="noreferrer">
          {t("staff.directions")}
        </TextLink>
        <p className="text-sm text-text-muted">
          {pointOf(data) ? t("staff.withPoint") : t("staff.noPoint")}
        </p>
      </section>
      <section aria-labelledby="products" className="flex flex-col gap-2">
        <h2 id="products" className="text-xl font-bold">
          {t("staff.products")}
        </h2>
        {subtotal !== null && shipping !== null ? (
          <OrderSummary lines={lines} subtotal={subtotal} shipping={shipping} />
        ) : (
          <ul>
            {data.items.map((item) => {
              const name = [item.product_name, variantName(item.option_values)]
                .filter(Boolean)
                .join(", ");
              return (
                <li key={name}>
                  {item.quantity} × {name}
                </li>
              );
            })}
          </ul>
        )}
      </section>
      {data.attempts.length > 0 && (
        <section aria-labelledby="attempts" className="flex flex-col gap-2">
          <h2 id="attempts" className="text-xl font-bold">
            {t("staff.attempts")}
          </h2>
          <ol>
            {data.attempts.map((attempt) => (
              <li key={attempt.created_at}>
                {formatMoment(attempt.created_at)} ·{" "}
                {attempt.delivered
                  ? t("staff.receivedBy", {
                      name: attempt.receiver_name,
                      document: attempt.receiver_document,
                    })
                  : t("staff.notDelivered")}
              </li>
            ))}
          </ol>
        </section>
      )}
    </>
  );
}

export default function OrderPage({ params }: Props) {
  const t = useTranslations("orders.staff");

  return (
    <Panel title={t("one")}>
      <Order params={params} />
    </Panel>
  );
}
