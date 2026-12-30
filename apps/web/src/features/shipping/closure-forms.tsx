"use client";

import { useTranslations } from "next-intl";
import { TextField } from "@/components/ui/text-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { addClosureAction, removeClosureAction } from "./actions";

export function ClosureForm() {
  const t = useTranslations("localities.closures");

  return (
    <CatalogForm action={addClosureAction} submit={t("add")}>
      {() => (
        <div className="flex w-full flex-col gap-4">
          <TextField label={t("day")} name="day" type="date" required />
          <TextField label={t("note")} name="note" maxLength={80} />
        </div>
      )}
    </CatalogForm>
  );
}

export function RemoveClosureForm({ id, day }: { id: string; day: string }) {
  const t = useTranslations("localities.closures");

  return (
    <CatalogForm
      action={removeClosureAction}
      submit={t("remove", { day })}
      variant="secondary"
      ids={{ closureId: id }}
    >
      {() => null}
    </CatalogForm>
  );
}
