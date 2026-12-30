"use client";

import { useTranslations } from "next-intl";
import { Checkbox } from "@/components/ui/checkbox";
import { TextField } from "@/components/ui/text-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { formatPesosInput } from "@/features/catalog/values";
import type { components } from "@/lib/api/schema";
import { updateLocalityAction } from "./actions";
import { WEEKDAYS } from "./constants";

export function LocalityForm({ locality }: { locality: components["schemas"]["LocalityOut"] }) {
  const t = useTranslations("localities");

  return (
    <CatalogForm
      action={updateLocalityAction}
      submit={t("save", { name: locality.name })}
      variant="secondary"
      ids={{ localityId: locality.id }}
    >
      {(state) => (
        <>
          <TextField
            label={t("fee")}
            description={t("feeHint")}
            name="fee"
            inputMode="decimal"
            defaultValue={locality.fee_cents === null ? "" : formatPesosInput(locality.fee_cents)}
            error={state.invalid?.includes("fee") && t("feeInvalid")}
          />
          <TextField
            label={t("freeFrom")}
            description={t("freeFromHint")}
            name="freeFrom"
            inputMode="decimal"
            defaultValue={
              locality.free_from_cents === null ? "" : formatPesosInput(locality.free_from_cents)
            }
            error={state.invalid?.includes("freeFrom") && t("feeInvalid")}
          />
          <fieldset className="flex flex-wrap gap-x-4">
            <legend className="text-sm font-medium">{t("days")}</legend>
            {WEEKDAYS.map((day) => (
              <Checkbox
                key={day}
                name={`day${day}`}
                label={t(`weekdays.${day}`)}
                defaultChecked={locality.weekdays.includes(day)}
              />
            ))}
          </fieldset>
          <Checkbox name="isActive" label={t("active")} defaultChecked={locality.is_active} />
        </>
      )}
    </CatalogForm>
  );
}
