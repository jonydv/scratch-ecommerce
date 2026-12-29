"use client";

import Image from "next/image";
import { useTranslations } from "next-intl";
import { type ChangeEvent, useState, useTransition } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { FileField } from "@/components/ui/file-field";
import { SelectField } from "@/components/ui/select-field";
import { addPhotoAction, removePhotoAction } from "./actions";
import { ACCEPTED_IMAGES, COLOR_OPTION_NAME, MAX_UPLOAD_BYTES, type Product } from "./constants";
import { FieldLabel } from "./field-label";
import { CatalogForm, Outcome } from "./form-shell";
import { PhotoPlaceholder } from "./photo-placeholder";
import type { CatalogState } from "./state";

/** Photos are sent as soon as they are chosen: there is no second button to find. */
function Uploader({ product }: { product: Product }) {
  const t = useTranslations("catalog.photos");
  const [state, setState] = useState<CatalogState>({});
  const [progress, setProgress] = useState({ current: 0, total: 0 });
  const [color, setColor] = useState("");
  const [pending, startTransition] = useTransition();
  const colors =
    product.options.find((option) => option.name.toLowerCase() === COLOR_OPTION_NAME)?.values ?? [];

  /** One request for each file, so that several photos do not add up to a huge one. */
  function upload(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const files = Array.from(input.files ?? []);
    // Emptied, so that choosing the same file again is noticed.
    input.value = "";
    if (!files.length) return;
    if (files.some((file) => file.size > MAX_UPLOAD_BYTES)) {
      setState({ error: "INVALID_IMAGE" });
      return;
    }
    setState({});
    startTransition(async () => {
      let outcome: CatalogState = {};
      for (const [index, file] of files.entries()) {
        setProgress({ current: index + 1, total: files.length });
        const data = new FormData();
        data.set("productId", product.id);
        data.set("color", color);
        data.set("file", file);
        outcome = await addPhotoAction(data);
        if (outcome.error) break;
      }
      setState(outcome);
    });
  }

  return (
    <div className="flex flex-col items-start gap-4">
      {colors.length > 0 && (
        <SelectField
          label={t("color")}
          value={color}
          onChange={(event) => setColor(event.target.value)}
          options={[
            { value: "", label: t("anyColor") },
            ...colors.map((value) => ({ value, label: value })),
          ]}
        />
      )}
      <FileField
        label={t("files")}
        description={t("filesHint")}
        accept={ACCEPTED_IMAGES}
        multiple
        disabled={pending}
        onChange={upload}
      />
      {pending && <p role="status">{t("uploading", progress)}</p>}
      <Outcome state={state} />
    </div>
  );
}

export function Photos({ product }: { product: Product }) {
  const t = useTranslations("catalog.photos");

  return (
    <>
      <p className="text-sm text-text-muted">
        <FieldLabel need="optional">{t("advice")}</FieldLabel>
      </p>
      {product.images.length === 0 && <PhotoPlaceholder className="w-full max-w-md self-start" />}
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
      <Uploader product={product} />
    </>
  );
}
