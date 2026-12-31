"use client";

import { useTranslations } from "next-intl";
import { TextField } from "@/components/ui/text-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { suspendRunAction } from "./actions";

/** It tells every customer of the day, so it takes opening and then confirming. */
export function SuspendRun({ day, label }: { day: string; label: string }) {
  const t = useTranslations("orders.fulfilment");

  return (
    <details className="print:hidden">
      <summary className="min-h-control cursor-pointer py-3 font-medium">
        {t("suspendTitle", { day: label })}
      </summary>
      <div className="flex flex-col gap-3">
        <p>{t("suspendHelp")}</p>
        <CatalogForm
          action={suspendRunAction}
          submit={t("suspend")}
          variant="secondary"
          ids={{ day }}
        >
          {() => (
            <div className="w-full">
              <TextField label={t("suspendReason")} name="note" maxLength={200} required />
            </div>
          )}
        </CatalogForm>
      </div>
    </details>
  );
}
