"use client";

import { useTranslations } from "next-intl";
import { type ChangeEvent, useState, useTransition } from "react";
import { FileField } from "@/components/ui/file-field";
import { moveCategoryAction, removeCategoryImageAction, setCategoryImageAction } from "./actions";
import { ACCEPTED_IMAGES, MAX_UPLOAD_BYTES } from "./constants";
import { CatalogForm, Outcome } from "./form-shell";
import type { CatalogState } from "./state";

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

/** The picture is sent as soon as it is dropped or chosen. */
function PictureUploader({ id, name }: Props) {
  const t = useTranslations("catalog.categories");
  const [state, setState] = useState<CatalogState>({});
  const [pending, startTransition] = useTransition();

  function upload(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    // Emptied, so that choosing the same file again is noticed.
    input.value = "";
    if (!file) return;
    if (file.size > MAX_UPLOAD_BYTES) return setState({ error: "INVALID_IMAGE" });
    setState({});
    const data = new FormData();
    data.set("categoryId", id);
    data.set("file", file);
    startTransition(async () => setState(await setCategoryImageAction(data)));
  }

  return (
    <>
      <FileField
        label={t("image", { name })}
        description={t("imageHint")}
        accept={ACCEPTED_IMAGES}
        disabled={pending}
        onChange={upload}
      />
      {pending && <p role="status">{t("uploading")}</p>}
      <Outcome state={state} />
    </>
  );
}

export function CategoryImageForms({ id, name, hasImage }: Props & { hasImage: boolean }) {
  const t = useTranslations("catalog.categories");

  return (
    <div className="flex flex-col items-start gap-4">
      <PictureUploader id={id} name={name} />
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
