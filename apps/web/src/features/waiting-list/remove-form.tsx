"use client";

import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { CatalogForm } from "@/features/catalog/form-shell";
import { removeFromWaitingListAction } from "./staff-actions";

export function RemoveForm({ entryId, email }: { entryId: string; email: string }) {
  const t = useTranslations("waitingList");

  return (
    <Dialog>
      <DialogTrigger render={<Button variant="ghost" />}>{t("remove", { email })}</DialogTrigger>
      <DialogContent title={t("confirmTitle")} description={email}>
        <CatalogForm action={removeFromWaitingListAction} submit={t("confirm")} ids={{ entryId }}>
          {() => null}
        </CatalogForm>
      </DialogContent>
    </Dialog>
  );
}
