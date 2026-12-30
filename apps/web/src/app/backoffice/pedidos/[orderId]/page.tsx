import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { formatPrice } from "@/components/ui/price";
import { ConfirmOrderForm } from "@/features/orders/confirm-form";
import { formatDay, formatMoment } from "@/features/orders/format";
import { OrderSummary } from "@/features/orders/summary";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";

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
  const canConfirm = data.needs_review && (staff.permissions as string[]).includes("manage_orders");

  return (
    <>
      <p className="font-display text-2xl font-bold">
        {t("page.number", { number: data.number })} · {t(`staff.status.${data.status}`)}
      </p>
      {data.needs_review && data.payment && (
        <Alert
          variant="warning"
          title={t("staff.received", {
            received: formatPrice(data.payment.received_cents),
            total: formatPrice(data.total_cents),
          })}
        />
      )}
      {canConfirm && <ConfirmOrderForm orderId={data.id} />}
      <dl className="flex flex-col gap-1">
        <dt className="text-sm text-text-muted">{t("staff.customer")}</dt>
        <dd>
          {data.full_name} · {data.email} · {data.phone}
        </dd>
        <dt className="text-sm text-text-muted">{t("staff.address")}</dt>
        <dd>
          {[data.street, data.street_number].filter(Boolean).join(" ")}, {data.locality_name}.{" "}
          {data.reference}
        </dd>
        <dt className="text-sm text-text-muted">{t("staff.delivery")}</dt>
        <dd>
          {formatDay(data.delivery_date)}
          {data.available_until &&
            ` · ${t("staff.availableUntil", { date: formatDay(data.available_until) })}`}
        </dd>
      </dl>
      <OrderSummary
        lines={data.items}
        subtotal={data.subtotal_cents}
        shipping={data.shipping_cents}
      />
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
      <section aria-labelledby="history" className="flex flex-col gap-2">
        <h2 id="history" className="text-xl font-bold">
          {t("staff.history")}
        </h2>
        <ol className="flex flex-col divide-y divide-divider">
          {data.history.map((entry) => (
            <li key={entry.created_at} className="py-2">
              {formatMoment(entry.created_at)} · {t(`staff.status.${entry.status}`)} ·{" "}
              {entry.by_staff ? t("staff.byStaff") : t("staff.bySystem")}
              {entry.reason && ` · ${entry.reason}`}
            </li>
          ))}
        </ol>
      </section>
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
