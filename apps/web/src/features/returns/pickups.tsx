import { getTranslations } from "next-intl/server";
import { buttonVariants } from "@/components/ui/button";
import { formatDay } from "@/features/orders/format";
import { mapLink } from "@/features/orders/map-link";
import { requireStaff } from "@/features/staff/current";
import { PickupForms } from "./step-forms";

/** In the delivery route: what has to be brought back. */
export async function Pickups() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/pickups");
  if (!data?.length) return null;
  const t = await getTranslations();

  return (
    <section aria-labelledby="pickups" className="flex flex-col gap-3">
      <h2 id="pickups" className="text-xl font-bold">
        {t("returns.staff.pickups")}
      </h2>
      <ul className="flex flex-col gap-3">
        {data.map((pickup) => (
          <li
            key={pickup.id}
            className="flex break-inside-avoid flex-col gap-3 rounded-lg border border-divider bg-card p-4"
          >
            <p className="text-sm font-medium text-text-muted">{pickup.locality_name}</p>
            <h3 className="text-lg font-bold">
              {pickup.full_name} · {pickup.number}
            </h3>
            {pickup.pickup_date && <p className="font-semibold">{formatDay(pickup.pickup_date)}</p>}
            <p>
              {[pickup.street, pickup.street_number].filter(Boolean).join(" ")}. {pickup.reference}
            </p>
            <p>{t("returns.staff.order", { number: pickup.order_number })}</p>
            <p>{pickup.phone}</p>
            <div className="flex flex-wrap gap-2 print:hidden">
              <a href={`tel:${pickup.phone}`} className={buttonVariants({ variant: "secondary" })}>
                {t("orders.fulfilment.call")}
                <span className="sr-only"> {pickup.full_name}</span>
              </a>
              <a
                href={mapLink(pickup)}
                target="_blank"
                rel="noreferrer"
                className={buttonVariants({ variant: "secondary" })}
              >
                {t("orders.staff.directions")}
                <span className="sr-only"> {pickup.full_name}</span>
              </a>
            </div>
            <div className="flex flex-col items-start gap-3 print:hidden">
              <PickupForms returnId={pickup.id} number={pickup.number} />
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
