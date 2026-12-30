"use client";

import { useTranslations } from "next-intl";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { confirmOrderAction } from "./actions";

export function ConfirmOrderForm({ orderId }: { orderId: string }) {
  const t = useTranslations("orders.staff");

  return (
    <CatalogForm action={confirmOrderAction} submit={t("confirm")} ids={{ orderId }}>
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
  );
}
