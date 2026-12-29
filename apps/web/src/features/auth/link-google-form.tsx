"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { linkGoogleAction } from "./actions";
import { FormError } from "./form-parts";

export function LinkGoogleForm() {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(linkGoogleAction, {});

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <p>{t("google.linkExplanation")}</p>
      <FormError state={state} />
      <TextField
        label={t("fields.password")}
        name="currentPassword"
        type="password"
        autoComplete="current-password"
        error={state.invalid?.currentPassword && t("fields.passwordRequired")}
      />
      <Button type="submit" loading={pending}>
        {t("google.link")}
      </Button>
    </form>
  );
}
