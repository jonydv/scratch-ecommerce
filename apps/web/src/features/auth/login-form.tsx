"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { loginAction, resendVerificationAction } from "./actions";
import { EmailField, FormError } from "./form-parts";

function ResendVerification({ email }: { email: string }) {
  const t = useTranslations("auth.login");
  const [state, action, pending] = useActionState(resendVerificationAction, {});

  if (state.done) return <Alert variant="success" title={t("resent")} />;

  return (
    <form action={action}>
      <input type="hidden" name="email" value={email} />
      <Button type="submit" variant="secondary" loading={pending}>
        {t("resend")}
      </Button>
    </form>
  );
}

export function LoginForm() {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(loginAction, {});

  return (
    <div className="flex flex-col gap-4">
      <form action={action} noValidate className="flex flex-col gap-4">
        <FormError state={state} />
        <EmailField state={state} />
        <TextField
          label={t("fields.password")}
          name="password"
          type="password"
          autoComplete="current-password"
          error={state.invalid?.password && t("fields.passwordRequired")}
        />
        <Button type="submit" loading={pending}>
          {t("login.submit")}
        </Button>
      </form>
      {state.error === "EMAIL_NOT_VERIFIED" && (
        <ResendVerification email={state.values?.email ?? ""} />
      )}
    </div>
  );
}
