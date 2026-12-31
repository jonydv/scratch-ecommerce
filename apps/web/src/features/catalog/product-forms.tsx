"use client";

import { useTranslations } from "next-intl";
import { Checkbox } from "@/components/ui/checkbox";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { RichTextField } from "@/components/ui/rich-text-field";
import {
  createCategoryAction,
  createProductAction,
  setStatusAction,
  updateProductAction,
} from "./actions";
import { type Category, MAX_OPTIONS, type Product, STATUS_CHANGES } from "./constants";
import { FieldLabel } from "./field-label";
import { CatalogForm } from "./form-shell";

export function CategoryForm({ count }: { count: number }) {
  const t = useTranslations("catalog.categories");

  return (
    <CatalogForm action={createCategoryAction} submit={t("create")}>
      {() => (
        // Emptied once the new category is on the list.
        <fieldset key={count} className="flex w-full flex-col gap-2">
          <legend className="text-lg font-semibold">{t("new")}</legend>
          <TextField
            label={<FieldLabel need="required">{t("name")}</FieldLabel>}
            name="name"
            required
          />
          <Checkbox name="requiresSizeGuide" label={t("requiresSizeGuide")} />
        </fieldset>
      )}
    </CatalogForm>
  );
}

function ProductFields({ product, categories }: { product?: Product; categories: Category[] }) {
  const t = useTranslations("catalog.product");

  return (
    <>
      <TextField
        className="w-full"
        label={<FieldLabel need="required">{t("name")}</FieldLabel>}
        name="name"
        defaultValue={product?.name}
        required
      />
      <TextField
        className="w-full"
        label={<FieldLabel need="optional">{t("brand")}</FieldLabel>}
        name="brand"
        defaultValue={product?.brand}
      />
      <SelectField
        className="w-full"
        label={<FieldLabel need="publish">{t("category")}</FieldLabel>}
        name="categoryId"
        defaultValue={product?.category_id ?? ""}
        options={[
          { value: "", label: t("noCategory") },
          ...categories.map((category) => ({ value: category.id, label: category.name })),
        ]}
      />
      <RichTextField
        className="w-full"
        label={<FieldLabel need="publish">{t("description")}</FieldLabel>}
        name="description"
        defaultValue={product?.description}
      />
      <RichTextField
        className="w-full"
        label={<FieldLabel need="publishByCategory">{t("sizeGuide")}</FieldLabel>}
        name="sizeGuide"
        defaultValue={product?.size_guide}
      />
      <Checkbox name="isFeatured" label={t("featured")} defaultChecked={product?.is_featured} />
    </>
  );
}

export function NewProductForm({ categories }: { categories: Category[] }) {
  const t = useTranslations("catalog.product");

  return (
    <CatalogForm action={createProductAction} submit={t("create")}>
      {() => (
        <>
          <p className="text-text-muted">{t("draftHint")}</p>
          <ProductFields categories={categories} />
          <fieldset className="flex w-full flex-col gap-4">
            <legend className="text-lg font-semibold">
              <FieldLabel need="optional">{t("options")}</FieldLabel>
            </legend>
            <p className="text-sm text-text-muted">{t("optionsHint")}</p>
            {Array.from({ length: MAX_OPTIONS }, (_, index) => (
              <div key={index} className="flex flex-col gap-2 sm:flex-row">
                <TextField
                  label={t("optionName", { number: index + 1 })}
                  name={`optionName${index}`}
                />
                <TextField
                  className="grow"
                  label={t("optionValues", { number: index + 1 })}
                  name={`optionValues${index}`}
                />
              </div>
            ))}
          </fieldset>
        </>
      )}
    </CatalogForm>
  );
}

export function ProductForm(props: { product: Product; categories: Category[] }) {
  const t = useTranslations("catalog.product");

  return (
    <CatalogForm
      action={updateProductAction}
      submit={t("save")}
      ids={{ productId: props.product.id }}
    >
      {() => <ProductFields {...props} />}
    </CatalogForm>
  );
}

export function StatusForms({ product }: { product: Product }) {
  const t = useTranslations("catalog.statusActions");

  return (
    <div className="flex flex-wrap items-start gap-4">
      {STATUS_CHANGES[product.status].map((status) => (
        <CatalogForm
          key={status}
          action={setStatusAction}
          submit={t(status)}
          variant={status === "published" ? "primary" : "secondary"}
          ids={{ productId: product.id, status }}
        >
          {() => null}
        </CatalogForm>
      ))}
    </div>
  );
}
