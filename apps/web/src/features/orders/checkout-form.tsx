"use client";

import { useTranslations } from "next-intl";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { placeOrderAction } from "./actions";

export type Known = Partial<
  Record<"email" | "fullName" | "phone" | "street" | "number" | "reference", string>
>;

type Props = {
  /** What the server worked out and the API will check again. */
  ids: Record<string, string>;
  known: Known;
};

export function CheckoutForm({ ids, known }: Props) {
  const t = useTranslations("orders.checkout");

  return (
    <CatalogForm action={placeOrderAction} submit={t("confirm")} ids={ids}>
      {() => (
        <div className="flex w-full flex-col gap-4">
          <h2 className="text-xl font-bold">{t("yourData")}</h2>
          <TextField
            label={t("fullName")}
            name="fullName"
            autoComplete="name"
            defaultValue={known.fullName}
            maxLength={120}
            required
          />
          <TextField
            label={t("email")}
            description={t("emailHint")}
            name="email"
            type="email"
            autoComplete="email"
            defaultValue={known.email}
            required
          />
          <TextField
            label={t("phone")}
            name="phone"
            type="tel"
            autoComplete="tel"
            defaultValue={known.phone}
            maxLength={20}
            required
          />
          <h2 className="text-xl font-bold">{t("delivery")}</h2>
          <TextField
            label={t("street")}
            name="street"
            autoComplete="address-line1"
            defaultValue={known.street}
            maxLength={120}
            required
          />
          <TextField label={t("number")} name="number" defaultValue={known.number} maxLength={20} />
          <TextareaField
            label={t("reference")}
            description={t("referenceHint")}
            name="reference"
            defaultValue={known.reference}
            rows={3}
            maxLength={300}
            required
          />
          <TextField
            label={t("availableUntil")}
            description={t("availableUntilHint")}
            name="availableUntil"
            type="date"
          />
          <h2 className="text-xl font-bold">{t("payment")}</h2>
          <p>{t("transfer")}</p>
        </div>
      )}
    </CatalogForm>
  );
}
