"use client";

import { useTranslations } from "next-intl";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import { LocationPicker } from "@/features/location/location-picker";
import { addAddressAction, removeAddressAction } from "./actions";

type Locality = { id: string; name: string };

export function AddressForm({ localities }: { localities: Locality[] }) {
  const t = useTranslations("addresses");

  return (
    <CatalogForm action={addAddressAction} submit={t("add")}>
      {() => (
        <div className="flex w-full flex-col gap-4">
          <SelectField
            label={t("locality")}
            name="localityId"
            placeholder={t("chooseLocality")}
            options={localities.map(({ id, name }) => ({ value: id, label: name }))}
            required
          />
          <TextField
            label={t("street")}
            name="street"
            autoComplete="address-line1"
            maxLength={120}
            required
          />
          <TextField label={t("number")} name="number" maxLength={20} />
          <TextareaField
            label={t("reference")}
            description={t("referenceHint")}
            name="reference"
            rows={3}
            maxLength={300}
            required
          />
          <LocationPicker />
          <TextField
            label={t("phone")}
            name="phone"
            type="tel"
            autoComplete="tel"
            maxLength={20}
            required
          />
        </div>
      )}
    </CatalogForm>
  );
}

export function RemoveAddressForm({ id, street }: { id: string; street: string }) {
  const t = useTranslations("addresses");

  return (
    <CatalogForm
      action={removeAddressAction}
      submit={t("remove", { street })}
      variant="secondary"
      ids={{ addressId: id }}
    >
      {() => null}
    </CatalogForm>
  );
}
