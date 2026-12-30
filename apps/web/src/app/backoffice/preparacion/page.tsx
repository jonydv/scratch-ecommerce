import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { formatDay } from "@/features/orders/format";
import { DeliveryForm, ReasonForm, StepButton } from "@/features/orders/fulfilment-forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { variantName } from "@/features/store/variants";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("orders.fulfilment"))("title") };
}

async function Fulfilment() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/fulfilment");
  const t = await getTranslations("orders");
  if (!data) return <Alert variant="danger" title={t("staff.unavailable")} />;
  if (!data.length) return <p>{t("fulfilment.empty")}</p>;
  // The API sends them sorted by day and run.
  const runs = Map.groupBy(data, (order) => `${order.delivery_date}|${order.zone}`);

  return (
    <>
      <p className="text-sm text-text-muted print:hidden">{t("fulfilment.print")}</p>
      {[...runs.values()].map((orders) => {
        const [{ delivery_date: day, zone }] = orders;
        return (
          <section key={`${day}${zone}`} className="flex flex-col gap-3">
            <h2 className="text-xl font-bold">
              {formatDay(day)} · {t(`fulfilment.zone.${zone}`)}
            </h2>
            <ul className="flex flex-col gap-3">
              {orders.map((order) => {
                const ids = { orderId: order.id, number: order.number };
                return (
                  <li
                    key={order.id}
                    className="flex break-inside-avoid flex-col gap-3 rounded-lg border border-divider bg-card p-4"
                  >
                    <h3 className="text-lg font-bold">
                      {t("page.number", { number: order.number })} ·{" "}
                      {t(`staff.status.${order.status}`)}
                    </h3>
                    <p>
                      <span className="font-semibold">{order.full_name}</span> · {order.phone}
                      <br />
                      {[order.street, order.street_number].filter(Boolean).join(" ")},{" "}
                      {order.locality_name}. {order.reference}
                    </p>
                    {order.available_until && (
                      <p>{t("staff.availableUntil", { date: formatDay(order.available_until) })}</p>
                    )}
                    <ul>
                      {order.items.map((item) => {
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
                    <div className="flex flex-col items-start gap-3 print:hidden">
                      {order.status === "paid" && <StepButton {...ids} step="preparation" />}
                      {order.status === "preparing" && <StepButton {...ids} step="dispatch" />}
                      {order.status === "in_transit" && (
                        <>
                          <DeliveryForm {...ids} />
                          <ReasonForm {...ids} step="failure" />
                        </>
                      )}
                      {order.status === "delivery_failed" && (
                        <>
                          {order.can_retry ? (
                            <StepButton {...ids} step="dispatch" />
                          ) : (
                            <p>{t("fulfilment.noRetry")}</p>
                          )}
                          <ReasonForm {...ids} step="return" />
                        </>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
    </>
  );
}

export default function FulfilmentPage() {
  const t = useTranslations("orders.fulfilment");

  return (
    <Panel title={t("title")}>
      <Fulfilment />
    </Panel>
  );
}
