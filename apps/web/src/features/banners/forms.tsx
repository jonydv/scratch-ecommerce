"use client";

import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { FileField } from "@/components/ui/file-field";
import { TextField } from "@/components/ui/text-field";
import { ACCEPTED_IMAGES } from "@/features/catalog/constants";
import { CatalogForm } from "@/features/catalog/form-shell";
import type { components } from "@/lib/api/schema";
import {
  addBannerAction,
  moveBannerAction,
  removeBannerAction,
  updateBannerAction,
} from "./actions";

type Banner = components["schemas"]["BannerOut"];

function Texts({ banner }: { banner?: Banner }) {
  const t = useTranslations("banners");

  return (
    <>
      <TextField
        label={t("bannerTitle")}
        name="title"
        maxLength={80}
        defaultValue={banner?.title}
        required
      />
      <TextField
        label={t("button")}
        name="button"
        maxLength={80}
        defaultValue={banner?.button}
        required
      />
      <TextField
        label={t("link")}
        description={t("linkHint")}
        name="link"
        defaultValue={banner?.link}
        required
      />
      <TextField
        label={t("altText")}
        description={t("altTextHint")}
        name="altText"
        maxLength={160}
        defaultValue={banner?.alt_text}
        required
      />
      <TextField
        label={t("firstDay")}
        name="firstDay"
        type="date"
        defaultValue={banner?.first_day ?? ""}
      />
      <TextField
        label={t("lastDay")}
        name="lastDay"
        type="date"
        defaultValue={banner?.last_day ?? ""}
      />
    </>
  );
}

export function NewBannerForm() {
  const t = useTranslations("banners");

  return (
    <CatalogForm action={addBannerAction} submit={t("add")}>
      {() => (
        <div className="flex w-full flex-col gap-4">
          <FileField
            label={t("wide")}
            description={t("wideHint")}
            name="wide"
            accept={ACCEPTED_IMAGES}
            required
          />
          <FileField
            label={t("narrow")}
            description={t("narrowHint")}
            name="narrow"
            accept={ACCEPTED_IMAGES}
          />
          <Texts />
        </div>
      )}
    </CatalogForm>
  );
}

export function EditBannerForm({ banner }: { banner: Banner }) {
  const t = useTranslations("banners");

  return (
    <CatalogForm
      action={updateBannerAction}
      submit={t("save", { title: banner.title })}
      variant="secondary"
      ids={{ bannerId: banner.id }}
    >
      {() => (
        <div className="flex w-full flex-col gap-4">
          <Texts banner={banner} />
        </div>
      )}
    </CatalogForm>
  );
}

export function MoveBannerForm({ banner }: { banner: Banner }) {
  const t = useTranslations("banners");

  return (
    <CatalogForm
      action={moveBannerAction}
      submit={t("up", { title: banner.title })}
      variant="secondary"
      ids={{ bannerId: banner.id }}
    >
      {() => null}
    </CatalogForm>
  );
}

export function RemoveBanner({ banner }: { banner: Banner }) {
  const t = useTranslations("banners");

  return (
    <Dialog>
      <DialogTrigger render={<Button variant="ghost" />}>
        {t("remove", { title: banner.title })}
      </DialogTrigger>
      <DialogContent title={t("confirmTitle")} description={banner.title}>
        <CatalogForm
          action={removeBannerAction}
          submit={t("confirm")}
          ids={{ bannerId: banner.id }}
        >
          {() => null}
        </CatalogForm>
      </DialogContent>
    </Dialog>
  );
}
