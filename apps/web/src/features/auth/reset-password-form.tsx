"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Button } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { resetPasswordAction } from "./actions";
import { FormError, NewPasswordField } from "./form-parts";
import { ROUTES } from "./routes";

export function ResetPasswordForm({ token }: { token: string }) {
  const t = useTranslations("auth.reset");
  const [state, action, pending] = useActionState(resetPasswordAction, {});

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      <input type="hidden" name="token" value={token} />
      <NewPasswordField state={state} label={t("newPassword")} />
      <Button type="submit" loading={pending}>
        {t("submit")}
      </Button>
      {state.error === "INVALID_OR_EXPIRED_LINK" && (
        <TextLink href={ROUTES.forgotPassword}>{t("askAgain")}</TextLink>
      )}
    </form>
  );
}
