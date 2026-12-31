"use client";

import { useTranslations } from "next-intl";
import { RadioGroup } from "@/components/ui/radio-group";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { variantName } from "@/features/store/variants";
import type { components } from "@/lib/api/schema";
import { exchangeStepAction, startExchangeAction } from "./actions";

type Line = components["schemas"]["ExchangeLineOut"];

function Note({ label, required }: { label: string; required?: boolean }) {
  return (
    <div className="w-full">
      <TextareaField label={label} name="note" rows={2} maxLength={300} required={required} />
    </div>
  );
}

export function StartExchangeForm({ orderId, lines }: { orderId: string; lines: Line[] }) {
  const t = useTranslations("returns.exchange");
  const most = Math.max(...lines.map((line) => line.quantity));
  const options = lines.flatMap((line) =>
    line.choices.map((choice) => ({
      value: `${line.item_id}|${choice.id}`,
      label: t("option", {
        product: line.product_name,
        old: variantName(line.option_values),
        new: variantName(choice.option_values),
        available: choice.available,
      }),
    })),
  );

  return (
    <details>
      <summary className="min-h-control cursor-pointer py-3 font-medium">{t("startTitle")}</summary>
      <div className="flex flex-col gap-3">
        <p>{t("startHelp")}</p>
        <CatalogForm action={startExchangeAction} submit={t("start")} ids={{ orderId }}>
          {() => (
            <div className="flex w-full flex-col gap-4">
              <SelectField label={t("change")} name="change" options={options} required />
              {most > 1 && (
                <TextField
                  label={t("quantity")}
                  name="quantity"
                  type="number"
                  min={1}
                  max={most}
                  defaultValue="1"
                />
              )}
            </div>
          )}
        </CatalogForm>
      </div>
    </details>
  );
}

export function VisitForms({ exchangeId, order }: { exchangeId: string; order: string }) {
  const t = useTranslations("returns.exchange");

  return (
    <>
      <CatalogForm
        action={exchangeStepAction}
        submit={t("handedOver", { order })}
        ids={{ exchangeId, step: "handover" }}
      >
        {() => null}
      </CatalogForm>
      <details>
        <summary className="min-h-control cursor-pointer py-3 font-medium">
          {t("failedTitle")}
        </summary>
        <CatalogForm
          action={exchangeStepAction}
          submit={t("failed", { order })}
          variant="secondary"
          ids={{ exchangeId, step: "visit-failure" }}
        >
          {() => <Note label={t("failedReason")} required />}
        </CatalogForm>
      </details>
    </>
  );
}

export function ExchangeInspectionForm({ exchangeId }: { exchangeId: string }) {
  const t = useTranslations("returns");

  return (
    <CatalogForm
      action={exchangeStepAction}
      submit={t("exchange.inspect")}
      ids={{ exchangeId, step: "inspection" }}
    >
      {() => (
        <div className="flex w-full flex-col gap-4">
          <RadioGroup
            legend={t("staff.inspection")}
            name="condition"
            defaultValue="fine"
            options={[
              { value: "fine", label: t("staff.fine") },
              { value: "damaged", label: t("staff.damaged") },
            ]}
          />
          <Note label={t("staff.inspectionNote")} />
        </div>
      )}
    </CatalogForm>
  );
}

export function CancelExchangeForm({ exchangeId }: { exchangeId: string }) {
  const t = useTranslations("returns.exchange");

  return (
    <details>
      <summary className="min-h-control cursor-pointer py-3 font-medium">
        {t("cancelTitle")}
      </summary>
      <CatalogForm
        action={exchangeStepAction}
        submit={t("cancel")}
        variant="secondary"
        ids={{ exchangeId, step: "cancellation" }}
      >
        {() => <Note label={t("cancelNote")} required />}
      </CatalogForm>
    </details>
  );
}
