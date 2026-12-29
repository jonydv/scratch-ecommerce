"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { type FormEvent, useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { SelectField } from "@/components/ui/select-field";
import { TextField } from "@/components/ui/text-field";
import { addPhotoAction, removePhotoAction } from "./actions";
import { ACCEPTED_IMAGES, COLOR_OPTION_NAME, MAX_UPLOAD_BYTES, type Product } from "./constants";
import { CatalogForm, Outcome } from "./form-shell";
import type { CatalogState } from "./state";

function UploadForm({ product }: { product: Product }) {
  const t = useTranslations("catalog.photos");
  const [state, setState] = useState<CatalogState>({});
  const [pending, startTransition] = useTransition();
  const colors =
    product.options.find((option) => option.name.toLowerCase() === COLOR_OPTION_NAME)?.values ?? [];

  /** One request for each file, so that several photos do not add up to a huge one. */
  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const files = data.getAll("files") as File[];
    if (files.some((file) => file.size > MAX_UPLOAD_BYTES)) {
      setState({ error: "INVALID_IMAGE" });
      return;
    }
    startTransition(async () => {
      let outcome: CatalogState = {};
      for (const file of files) {
        data.set("file", file);
        data.delete("files");
        outcome = await addPhotoAction(data);
        if (outcome.error) break;
      }
      if (!outcome.error) form.reset();
      setState(outcome);
    });
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col items-start gap-4">
      <input type="hidden" name="productId" value={product.id} />
      <TextField
        label={t("files")}
        description={t("filesHint")}
        name="files"
        type="file"
        accept={ACCEPTED_IMAGES}
        multiple
        required
      />
      {colors.length > 0 && (
        <SelectField
          label={t("color")}
          name="color"
          options={[
            { value: "", label: t("anyColor") },
            ...colors.map((color) => ({ value: color, label: color })),
          ]}
        />
      )}
      <Outcome state={state} />
      <Button type="submit" variant="secondary" loading={pending}>
        {t("upload")}
      </Button>
    </form>
  );
}

export function Photos({ product }: { product: Product }) {
  const t = useTranslations("catalog.photos");

  return (
    <>
      <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3">
        {product.images.map((image, index) => {
          const label = t("alt", { number: index + 1, name: product.name, color: image.color });
          return (
            <li key={image.id} className="flex flex-col items-start gap-2">
              <Image
                src={`/media/${image.key}`}
                alt={label}
                width={image.width}
                height={image.height}
                unoptimized
                className="aspect-square w-full rounded-md border border-divider object-contain"
              />
              {image.color && <p className="text-sm">{image.color}</p>}
              <Dialog>
                <DialogTrigger render={<Button variant="ghost" />}>
                  {t("remove", { number: index + 1 })}
                </DialogTrigger>
                <DialogContent title={t("confirmTitle")} description={label}>
                  <CatalogForm
                    action={removePhotoAction}
                    submit={t("confirm")}
                    ids={{ productId: product.id, imageId: image.id }}
                  >
                    {() => null}
                  </CatalogForm>
                </DialogContent>
              </Dialog>
            </li>
          );
        })}
      </ul>
      <UploadForm product={product} />
    </>
  );
}
