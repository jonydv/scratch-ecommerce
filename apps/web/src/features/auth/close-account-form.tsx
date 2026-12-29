"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { closeAccountAction } from "./actions";
import { FormError } from "./form-parts";

export function CloseAccountForm() {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(closeAccountAction, {});

  if (state.done) return <Alert variant="success" title={t("close.done")} />;

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <p>{t("close.warning")}</p>
      <FormError state={state} />
      <TextField
        label={t("close.password")}
        name="currentPassword"
        type="password"
        autoComplete="current-password"
        error={state.invalid?.currentPassword && t("fields.passwordRequired")}
      />
      <Button type="submit" variant="danger" loading={pending}>
        {t("close.submit")}
      </Button>
    </form>
  );
}
