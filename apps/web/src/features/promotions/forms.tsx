"use client";

import { useTranslations } from "next-intl";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { createPromotionAction, endPromotionAction } from "./actions";

type Target = { value: string; label: string };

export function PromotionForm({ targets }: { targets: Target[] }) {
  const t = useTranslations("promotions");

  return (
    <CatalogForm action={createPromotionAction} submit={t("create")}>
      {(state) => (
        <div className="flex w-full flex-col gap-4">
          <TextField label={t("name")} name="name" required />
          <SelectField
            label={t("target")}
            name="target"
            placeholder={t("chooseTarget")}
            options={targets}
            required
          />
          <SelectField
            label={t("kind")}
            name="kind"
            defaultValue="percent"
            options={[
              { value: "percent", label: t("percent") },
              { value: "fixed_price", label: t("fixedPrice") },
            ]}
          />
          <TextField
            label={t("value")}
            description={t("valueHint")}
            name="value"
            inputMode="decimal"
            error={state.invalid && t("valueInvalid")}
            required
          />
          <TextField label={t("firstDay")} name="firstDay" type="date" required />
          <TextField label={t("lastDay")} name="lastDay" type="date" required />
        </div>
      )}
    </CatalogForm>
  );
}

export function EndPromotionForm({ id, name }: { id: string; name: string }) {
  const t = useTranslations("promotions");

  return (
    <CatalogForm
      action={endPromotionAction}
      submit={t("end", { name })}
      variant="secondary"
      ids={{ promotionId: id }}
    >
      {() => null}
    </CatalogForm>
  );
}
