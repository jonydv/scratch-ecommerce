"use client";

import { useTranslations } from "next-intl";
import { TextField } from "@/components/ui/text-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { suspendRunAction } from "./actions";

/** Both ways in UTC, so that no time zone moves the date. */
function dayAfter(day: string): string {
  const next = new Date(`${day}T00:00:00Z`);
  next.setUTCDate(next.getUTCDate() + 1);
  return next.toISOString().slice(0, "YYYY-MM-DD".length);
}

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
            <div className="flex w-full flex-col gap-3">
              <TextField label={t("suspendReason")} name="note" maxLength={200} required />
              <TextField
                label={t("suspendNewDay")}
                description={t("suspendNewDayHelp")}
                name="newDay"
                type="date"
                min={dayAfter(day)}
              />
            </div>
          )}
        </CatalogForm>
      </div>
    </details>
  );
}
