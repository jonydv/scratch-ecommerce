import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { formatPrice } from "@/components/ui/price";
import { formatDay } from "@/features/orders/format";
import { requireStaff } from "@/features/staff/current";
import { ClosureForm, InspectionForm, PickupForms, RefundForms } from "./step-forms";

type Props = { orderId: string; permissions: string[] };

/** Inside an order: how its arrepentimiento is going and what comes next. */
export async function Procedure({ orderId, permissions }: Props) {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/orders/{order_id}/return", {
    params: { path: { order_id: orderId } },
  });
  if (!data) return null;
  const t = await getTranslations("returns");
  const can = (permission: string) => permissions.includes(permission);
  const ids = { returnId: data.id, number: data.number };

  return (
    <section
      aria-labelledby="procedure"
      className="flex flex-col items-start gap-3 rounded-lg border border-divider bg-card p-4"
    >
      <h2 id="procedure" className="text-xl font-bold">
        {t("number", { number: data.number })} · {t(`staff.status.${data.status}`)}
      </h2>
      {data.reason && <p>{t("staff.reasonGiven", { reason: data.reason })}</p>}
      {data.damaged && <p>{t("staff.damagedNote", { note: data.inspection_note })}</p>}
      {data.closing_note && <p>{t("staff.closedNote", { note: data.closing_note })}</p>}
      {data.refunded_cents !== null && (
        <p>
          {t("staff.refundedNote", {
            amount: formatPrice(data.refunded_cents),
            note: data.refund_note,
          })}
        </p>
      )}
      <p className="font-semibold">
        {t("staff.column.next")}: {t(`staff.step.${data.step}`)}
      </p>
      {data.step === "pickup" && (
        <>
          {data.pickup_date && <p>{t("staff.pickupOn", { date: formatDay(data.pickup_date) })}</p>}
          {can("deliver_orders") && <PickupForms {...ids} />}
        </>
      )}
      {data.step === "inspect" && can("prepare_orders") && <InspectionForm returnId={data.id} />}
      {data.step === "refund" && data.refund_failed && (
        <Alert variant="danger" title={t("staff.refundFailed")} />
      )}
      {data.step === "refund" &&
        (can("refund_orders") && data.received_cents !== null ? (
          <RefundForms {...ids} amount={formatPrice(data.received_cents)} />
        ) : (
          <p>{t("staff.onlyAdmin")}</p>
        ))}
      {data.step === "wait_for_refund" && <p>{t("staff.sent")}</p>}
      {data.can_close && can("manage_orders") && <ClosureForm {...ids} />}
    </section>
  );
}
