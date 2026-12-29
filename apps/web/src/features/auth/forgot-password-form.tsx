"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { forgotPasswordAction } from "./actions";
import { EmailField, FormError } from "./form-parts";

export function ForgotPasswordForm() {
  const t = useTranslations("auth.forgot");
  const [state, action, pending] = useActionState(forgotPasswordAction, {});

  if (state.done) {
    return (
      <Alert variant="success" title={t("doneTitle")}>
        {t("doneBody", { email: state.values?.email ?? "" })}
      </Alert>
    );
  }

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      <EmailField state={state} />
      <Button type="submit" loading={pending}>
        {t("submit")}
      </Button>
    </form>
  );
}
