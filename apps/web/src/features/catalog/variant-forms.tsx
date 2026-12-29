"use client";

import { useTranslations } from "next-intl";
import { Checkbox } from "@/components/ui/checkbox";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { moveStockAction, updateVariantAction } from "./actions";
import { MEASURES, STOCK_REASONS, type Variant } from "./constants";
import { FieldLabel } from "./field-label";
import { CatalogForm } from "./form-shell";
import { formatPesosInput } from "./values";

type Props = { productId: string; variant: Variant };

export function VariantForm({ productId, variant }: Props) {
  const t = useTranslations("catalog.variant");

  return (
    <CatalogForm
      action={updateVariantAction}
      submit={t("save")}
      ids={{ productId, variantId: variant.id }}
    >
      {(state) => (
        <div className="grid w-full gap-4 sm:grid-cols-2">
          <TextField
            label={<FieldLabel need="publish">{t("price")}</FieldLabel>}
            name="price"
            inputMode="decimal"
            defaultValue={variant.price_cents ? formatPesosInput(variant.price_cents) : ""}
            error={state.invalid?.includes("price") && t("priceInvalid")}
          />
          <TextField
            label={<FieldLabel need="required">{t("sku")}</FieldLabel>}
            name="sku"
            defaultValue={variant.sku}
            required
          />
          <TextField
            label={<FieldLabel need="optional">{t("barcode")}</FieldLabel>}
            name="barcode"
            defaultValue={variant.barcode}
          />
          {MEASURES.map((measure) => (
            <TextField
              key={measure}
              label={<FieldLabel need="optional">{t(measure)}</FieldLabel>}
              name={measure}
              inputMode="numeric"
              defaultValue={variant[measure] ?? ""}
              error={state.invalid?.includes(measure) && t("measureInvalid")}
            />
          ))}
          <Checkbox name="isActive" label={t("isActive")} defaultChecked={variant.is_active} />
        </div>
      )}
    </CatalogForm>
  );
}

export function StockForm({ productId, variant }: Props) {
  const t = useTranslations("catalog.stock");

  return (
    <CatalogForm
      action={moveStockAction}
      submit={t("save")}
      variant="secondary"
      ids={{ productId, variantId: variant.id }}
    >
      {(state) => (
        // Emptied once the balance changes, so that a movement is not sent twice.
        <div key={variant.stock ?? "none"} className="grid w-full gap-4 sm:grid-cols-2">
          <TextField
            label={<FieldLabel need="required">{t("quantity")}</FieldLabel>}
            description={t("quantityHint")}
            name="quantity"
            inputMode="numeric"
            required
            error={state.invalid && t("quantityInvalid")}
          />
          <SelectField
            label={t("reason")}
            name="reason"
            defaultValue={variant.stock === null ? "initial" : "purchase"}
            options={STOCK_REASONS.map((value) => ({ value, label: t(`reasons.${value}`) }))}
          />
        </div>
      )}
    </CatalogForm>
  );
}
