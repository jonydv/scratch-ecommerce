import { useTranslations } from "next-intl";
import { DeliveryForm, ReasonForm, StepButton } from "./fulfilment-forms";

type Props = {
  order: { id: string; number: string; status: string; can_retry: boolean; withdrawn: boolean };
  /** What the person may do. The API checks each step again. */
  prepare: boolean;
  deliver: boolean;
};

/** The one thing that comes next for an order. */
export function NextStep({ order, prepare, deliver }: Props) {
  const t = useTranslations("orders.fulfilment");
  const ids = { orderId: order.id, number: order.number };

  if (order.status === "paid") {
    return prepare ? <StepButton {...ids} step="preparation" /> : null;
  }
  if (!deliver) return null;
  // The customer took it back: the only step left is bringing it to the store.
  if (order.withdrawn) {
    if (order.status !== "in_transit") return null;
    return (
      <>
        <p className="font-semibold text-danger">{t("doNotDeliver")}</p>
        <ReasonForm {...ids} step="failure" title="bringBackTitle" submit="bringBack" />
      </>
    );
  }
  if (order.status === "preparing") return <StepButton {...ids} step="dispatch" />;
  if (order.status === "in_transit") {
    return (
      <>
        <DeliveryForm {...ids} />
        <ReasonForm {...ids} step="failure" />
      </>
    );
  }
  if (order.status !== "delivery_failed") return null;

  return (
    <>
      {order.can_retry ? <StepButton {...ids} step="dispatch" /> : <p>{t("noRetry")}</p>}
      <ReasonForm {...ids} step="return" />
    </>
  );
}
