"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { changeEmailAction } from "./actions";
import { FormError } from "./form-parts";

export function ChangeEmailForm() {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(changeEmailAction, {});

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      {state.done && (
        <Alert variant="success" title={t("changeEmail.sent", { email: state.values!.email! })} />
      )}
      <TextField
        label={t("changeEmail.newEmail")}
        name="newEmail"
        type="email"
        autoComplete="email"
        defaultValue={state.done ? "" : state.values?.email}
        error={state.invalid?.newEmail && t("fields.emailInvalid")}
      />
      <TextField
        label={t("changeEmail.password")}
        name="currentPassword"
        type="password"
        autoComplete="current-password"
        error={state.invalid?.currentPassword && t("fields.passwordRequired")}
      />
      <Button type="submit" variant="secondary" loading={pending}>
        {t("changeEmail.submit")}
      </Button>
    </form>
  );
}
