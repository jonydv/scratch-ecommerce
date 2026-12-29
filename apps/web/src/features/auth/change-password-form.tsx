"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { changePasswordAction } from "./actions";
import { FormError, NewPasswordField } from "./form-parts";

export function ChangePasswordForm() {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(changePasswordAction, {});

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      {state.done && <Alert variant="success" title={t("account.passwordChanged")} />}
      <TextField
        label={t("account.currentPassword")}
        name="currentPassword"
        type="password"
        autoComplete="current-password"
        error={state.invalid?.currentPassword && t("fields.passwordRequired")}
      />
      <NewPasswordField state={state} label={t("reset.newPassword")} />
      <Button type="submit" variant="secondary" loading={pending}>
        {t("account.changePassword")}
      </Button>
    </form>
  );
}
