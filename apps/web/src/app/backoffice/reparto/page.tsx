import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { buttonVariants } from "@/components/ui/button";
import { pointOf } from "@/features/location/point";
import { formatDay } from "@/features/orders/format";
import { DepartureButton } from "@/features/orders/fulfilment-forms";
import { mapLink } from "@/features/orders/map-link";
import { NextStep } from "@/features/orders/next-step";
import { SuspendRun } from "@/features/orders/suspend-run";
import { ExchangeVisits } from "@/features/returns/exchange";
import { Pickups } from "@/features/returns/pickups";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { variantName } from "@/features/store/variants";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("orders.fulfilment"))("title") };
}

async function Route() {
  const { client, staff } = await requireStaff();
  const canSuspend = (staff.permissions as string[]).includes("manage_orders");
  const { data } = await client.GET("/api/v1/staff/route");
  const t = await getTranslations("orders");
  if (!data) return <Alert variant="danger" title={t("staff.unavailable")} />;
  // The API sends them sorted by day and run.
  const days = Map.groupBy(data, (order) => order.delivery_date);

  return (
    <>
      <Pickups />
      <ExchangeVisits />
      {!data.length && <p>{t("fulfilment.empty")}</p>}
      <p className="text-sm text-text-muted print:hidden">{t("fulfilment.print")}</p>
      {[...days].map(([day, orders]) => {
        const ready = orders.filter((order) => order.status === "preparing");
        return (
          <section key={day} className="flex flex-col gap-3">
            <h2 className="text-xl font-bold">{formatDay(day)}</h2>
            {ready.length > 0 && (
              <div className="print:hidden">
                <DepartureButton orderIds={ready.map((order) => order.id)} />
              </div>
            )}
            {canSuspend && <SuspendRun day={day} label={formatDay(day)} />}
            <ul className="flex flex-col gap-3">
              {orders.map((order) => (
                <li
                  key={order.id}
                  className="flex break-inside-avoid flex-col gap-3 rounded-lg border border-divider bg-card p-4"
                >
                  <p className="text-sm font-medium text-text-muted">
                    {t(`fulfilment.zone.${order.zone}`)} · {order.locality_name}
                  </p>
                  <h3 className="text-lg font-bold">
                    {order.full_name} · {order.number}
                  </h3>
                  <p className="font-semibold">{t(`staff.status.${order.status}`)}</p>
                  <p>
                    {[order.street, order.street_number].filter(Boolean).join(" ")}.{" "}
                    {order.reference}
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
                  <p className="print:block">{order.phone}</p>
                  {!pointOf(order) && (
                    <p className="text-sm text-text-muted print:hidden">{t("staff.noPoint")}</p>
                  )}
                  <div className="flex flex-wrap gap-2 print:hidden">
                    <a
                      href={`tel:${order.phone}`}
                      className={buttonVariants({ variant: "secondary" })}
                    >
                      {t("fulfilment.call")}
                      <span className="sr-only"> {order.full_name}</span>
                    </a>
                    <a
                      href={mapLink(order)}
                      target="_blank"
                      rel="noreferrer"
                      className={buttonVariants({ variant: "secondary" })}
                    >
                      {t("staff.directions")}
                      <span className="sr-only"> {order.full_name}</span>
                    </a>
                  </div>
                  <div className="flex flex-col items-start gap-3 print:hidden">
                    <NextStep order={order} prepare={false} deliver />
                  </div>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </>
  );
}

export default function RoutePage() {
  const t = useTranslations("orders.fulfilment");

  return (
    <Panel title={t("title")}>
      <Route />
    </Panel>
  );
}
