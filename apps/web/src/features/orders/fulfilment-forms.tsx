"use client";

import { useTranslations } from "next-intl";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { departAction, fulfilmentStepAction } from "./actions";

type Props = { orderId: string; number: string };

/** A step with nothing to fill in. */
export function StepButton({
  orderId,
  number,
  step,
}: Props & { step: "preparation" | "dispatch" }) {
  const t = useTranslations("orders.fulfilment");

  return (
    <CatalogForm action={fulfilmentStepAction} submit={t(step, { number })} ids={{ orderId, step }}>
      {() => null}
    </CatalogForm>
  );
}

export function DeliveryForm({ orderId, number }: Props) {
  const t = useTranslations("orders.fulfilment");

  return (
    <CatalogForm
      action={fulfilmentStepAction}
      submit={t("delivery", { number })}
      ids={{ orderId, step: "delivery" }}
    >
      {() => (
        <div className="flex w-full flex-col gap-4">
          <TextField label={t("receiverName")} name="receiverName" maxLength={120} required />
          <TextField
            label={t("receiverDocument")}
            name="receiverDocument"
            inputMode="numeric"
            minLength={6}
            maxLength={20}
            required
          />
        </div>
      )}
    </CatalogForm>
  );
}

type ReasonProps = Props & {
  step: "failure" | "return";
  /** Other words for the same step. */
  title?: "bringBackTitle";
  submit?: "bringBack";
};

export function ReasonForm({ orderId, number, step, title, submit }: ReasonProps) {
  const t = useTranslations("orders.fulfilment");

  return (
    <details>
      <summary className="min-h-control cursor-pointer py-3 font-medium">
        {t(title ?? `${step}Title`)}
      </summary>
      <CatalogForm
        action={fulfilmentStepAction}
        submit={t(submit ?? step, { number })}
        variant="secondary"
        ids={{ orderId, step }}
      >
        {() => (
          <div className="w-full">
            <TextareaField
              label={t("reason")}
              description={t("reasonHint")}
              name="reason"
              rows={2}
              maxLength={300}
              required
            />
          </div>
        )}
      </CatalogForm>
    </details>
  );
}

/** Everything that is ready for one day leaves with a single touch. */
export function DepartureButton({ orderIds }: { orderIds: string[] }) {
  const t = useTranslations("orders.fulfilment");

  return (
    <CatalogForm action={departAction} submit={t("departAll", { n: orderIds.length })}>
      {() => orderIds.map((id) => <input key={id} type="hidden" name="orderId" value={id} />)}
    </CatalogForm>
  );
}
