"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Checkbox } from "@/components/ui/checkbox";
import { RadioGroup } from "@/components/ui/radio-group";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { LocationPicker } from "@/features/location/location-picker";
import { pointOf } from "@/features/location/point";
import type { components } from "@/lib/api/schema";
import { placeOrderAction } from "./actions";

type Address = components["schemas"]["AddressOut"];

/** What is already known of a signed-in customer. */
export type Known = { email: string; fullName: string; addresses: Address[] };

const ANOTHER = "another";

type Props = {
  /** What the server worked out and the API will check again. */
  ids: Record<string, string>;
  known?: Known;
};

export function CheckoutForm({ ids, known }: Props) {
  const t = useTranslations("orders.checkout");
  const addresses = known?.addresses ?? [];
  const [choice, setChoice] = useState(addresses[0]?.id ?? ANOTHER);
  const saved = addresses.find((address) => address.id === choice);

  return (
    <CatalogForm action={placeOrderAction} submit={t("confirm")} ids={ids}>
      {() => (
        <div className="flex w-full flex-col gap-4">
          <h2 className="text-xl font-bold">{t("yourData")}</h2>
          <TextField
            label={t("fullName")}
            name="fullName"
            autoComplete="name"
            defaultValue={known?.fullName}
            maxLength={120}
            required
          />
          <TextField
            label={t("email")}
            description={t("emailHint")}
            name="email"
            type="email"
            autoComplete="email"
            defaultValue={known?.email}
            required
          />
          <h2 className="text-xl font-bold">{t("delivery")}</h2>
          {addresses.length > 0 && (
            <RadioGroup
              legend={t("savedAddresses")}
              value={choice}
              onValueChange={setChoice}
              options={[
                ...addresses.map((address) => ({
                  value: address.id,
                  label: `${address.street} ${address.number}`.trim(),
                })),
                { value: ANOTHER, label: t("anotherAddress") },
              ]}
            />
          )}
          {/* Choosing another address starts its fields over. */}
          <div key={choice} className="flex flex-col gap-4">
            <TextField
              label={t("phone")}
              name="phone"
              type="tel"
              autoComplete="tel"
              defaultValue={saved?.phone}
              maxLength={20}
              required
            />
            <TextField
              label={t("street")}
              name="street"
              autoComplete="address-line1"
              defaultValue={saved?.street}
              maxLength={120}
              required
            />
            <TextField
              label={t("number")}
              name="number"
              defaultValue={saved?.number}
              maxLength={20}
            />
            <TextareaField
              label={t("reference")}
              description={t("referenceHint")}
              name="reference"
              defaultValue={saved?.reference}
              rows={3}
              maxLength={300}
              required
            />
            <LocationPicker initial={saved && pointOf(saved)} />
            {known && !saved && <Checkbox label={t("saveAddress")} name="saveAddress" />}
          </div>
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
