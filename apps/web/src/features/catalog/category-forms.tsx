"use client";

import { useTranslations } from "next-intl";
import { TextField } from "@/components/ui/text-field";
import { moveCategoryAction, removeCategoryImageAction, setCategoryImageAction } from "./actions";
import { ACCEPTED_IMAGES } from "./constants";
import { CatalogForm } from "./form-shell";

type Props = { id: string; name: string };

export function MoveCategoryForm({ id, name }: Props) {
  const t = useTranslations("catalog.categories");

  return (
    <CatalogForm
      action={moveCategoryAction}
      submit={t("up", { name })}
      variant="secondary"
      ids={{ categoryId: id }}
    >
      {() => null}
    </CatalogForm>
  );
}

export function CategoryImageForms({ id, name, hasImage }: Props & { hasImage: boolean }) {
  const t = useTranslations("catalog.categories");

  return (
    <div className="flex flex-col items-start gap-4">
      <CatalogForm
        action={setCategoryImageAction}
        submit={t("saveImage", { name })}
        variant="secondary"
        ids={{ categoryId: id }}
      >
        {() => (
          <TextField
            label={t("image", { name })}
            description={t("imageHint")}
            name="file"
            type="file"
            accept={ACCEPTED_IMAGES}
            required
          />
        )}
      </CatalogForm>
      {hasImage && (
        <CatalogForm
          action={removeCategoryImageAction}
          submit={t("removeImage", { name })}
          variant="secondary"
          ids={{ categoryId: id }}
        >
          {() => null}
        </CatalogForm>
      )}
    </div>
  );
}
