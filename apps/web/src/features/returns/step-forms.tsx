"use client";

import { useTranslations } from "next-intl";
import { RadioGroup } from "@/components/ui/radio-group";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { returnStepAction } from "./actions";

type Props = { returnId: string; number: string };

function Note({ label, required }: { label: string; required?: boolean }) {
  return (
    <div className="w-full">
      <TextareaField label={label} name="note" rows={2} maxLength={300} required={required} />
    </div>
  );
}

export function PickupForms({ returnId, number }: Props) {
  const t = useTranslations("returns.staff");

  return (
    <>
      <CatalogForm
        action={returnStepAction}
        submit={t("collected", { number })}
        ids={{ returnId, step: "pickup" }}
      >
        {() => null}
      </CatalogForm>
      <details>
        <summary className="min-h-control cursor-pointer py-3 font-medium">
          {t("failedTitle")}
        </summary>
        <CatalogForm
          action={returnStepAction}
          submit={t("failed", { number })}
          variant="secondary"
          ids={{ returnId, step: "pickup-failure" }}
        >
          {() => <Note label={t("failedReason")} required />}
        </CatalogForm>
      </details>
    </>
  );
}

export function InspectionForm({ returnId }: { returnId: string }) {
  const t = useTranslations("returns.staff");

  return (
    <CatalogForm
      action={returnStepAction}
      submit={t("inspect")}
      ids={{ returnId, step: "inspection" }}
    >
      {() => (
        <div className="flex w-full flex-col gap-4">
          <RadioGroup
            legend={t("inspection")}
            name="condition"
            defaultValue="fine"
            options={[
              { value: "fine", label: t("fine") },
              { value: "damaged", label: t("damaged") },
            ]}
          />
          <Note label={t("inspectionNote")} />
        </div>
      )}
    </CatalogForm>
  );
}

/** Money leaves for good, so it takes opening and then confirming. */
export function RefundForms({ returnId, number, amount }: Props & { amount: string }) {
  const t = useTranslations("returns.staff");

  return (
    <>
      <details>
        <summary className="min-h-control cursor-pointer py-3 font-medium">
          {t("sendTitle", { amount })}
        </summary>
        <div className="flex flex-col gap-3">
          <p>{t("sendHelp")}</p>
          <CatalogForm
            action={returnStepAction}
            submit={t("send", { number })}
            ids={{ returnId, step: "talo-refund" }}
          >
            {() => null}
          </CatalogForm>
        </div>
      </details>
      <details>
        <summary className="min-h-control cursor-pointer py-3 font-medium">
          {t("byHandTitle")}
        </summary>
        <div className="flex flex-col gap-3">
          <p>{t("refundHelp", { amount })}</p>
          <CatalogForm
            action={returnStepAction}
            submit={t("refund", { number })}
            variant="secondary"
            ids={{ returnId, step: "refund" }}
          >
            {() => <Note label={t("refundNote")} required />}
          </CatalogForm>
        </div>
      </details>
    </>
  );
}

export function ClosureForm({ returnId, number }: Props) {
  const t = useTranslations("returns.staff");

  return (
    <details>
      <summary className="min-h-control cursor-pointer py-3 font-medium">{t("closeTitle")}</summary>
      <CatalogForm
        action={returnStepAction}
        submit={t("close", { number })}
        variant="secondary"
        ids={{ returnId, step: "closure" }}
      >
        {() => <Note label={t("closeNote")} required />}
      </CatalogForm>
    </details>
  );
}
