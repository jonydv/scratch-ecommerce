"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { registerAction } from "./actions";
import { EmailField, FormError, NewPasswordField } from "./form-parts";

export function RegisterForm() {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(registerAction, {});

  if (state.done) {
    return (
      <Alert variant="success" title={t("register.doneTitle")}>
        {t("register.doneBody", { email: state.values?.email ?? "" })}
      </Alert>
    );
  }

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      <TextField
        label={t("fields.fullName")}
        name="fullName"
        autoComplete="name"
        defaultValue={state.values?.fullName}
        error={state.invalid?.fullName && t("fields.fullNameRequired")}
      />
      <EmailField state={state} />
      <NewPasswordField state={state} />
      <Button type="submit" loading={pending}>
        {t("register.submit")}
      </Button>
    </form>
  );
}
