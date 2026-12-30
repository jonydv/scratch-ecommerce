"use client";

import { useTranslations } from "next-intl";
import { Checkbox } from "@/components/ui/checkbox";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { CatalogForm } from "@/features/catalog/form-shell";
import type { components } from "@/lib/api/schema";
import { updateNoticeAction, updatePageAction } from "./actions";

export function PageForm({ page }: { page: components["schemas"]["PageOut"] }) {
  const t = useTranslations("content");

  return (
    <CatalogForm
      action={updatePageAction}
      submit={t("savePage", { title: page.title })}
      variant="secondary"
      ids={{ slug: page.slug }}
    >
      {() => (
        <div className="flex w-full flex-col gap-4">
          <TextField label={t("pageTitle")} name="title" defaultValue={page.title} required />
          <TextareaField label={t("body")} name="body" rows={10} defaultValue={page.body} />
          <Checkbox name="isPublished" label={t("published")} defaultChecked={page.is_published} />
        </div>
      )}
    </CatalogForm>
  );
}

export function NoticeForm({ notice }: { notice: components["schemas"]["NoticeIn"] }) {
  const t = useTranslations("content");

  return (
    <CatalogForm action={updateNoticeAction} submit={t("saveNotice")}>
      {() => (
        <div className="flex w-full flex-col gap-4">
          <TextField
            label={t("noticeText")}
            description={t("noticeHint")}
            name="text"
            maxLength={160}
            defaultValue={notice.text}
          />
          <TextField
            label={t("link")}
            description={t("linkHint")}
            name="link"
            defaultValue={notice.link}
          />
          <TextField
            label={t("firstDay")}
            name="firstDay"
            type="date"
            defaultValue={notice.first_day ?? ""}
          />
          <TextField
            label={t("lastDay")}
            name="lastDay"
            type="date"
            defaultValue={notice.last_day ?? ""}
          />
        </div>
      )}
    </CatalogForm>
  );
}
