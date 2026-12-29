"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { confirmNewEmailAction } from "./actions";
import { FormError } from "./form-parts";
import { ROUTES } from "./routes";

export function ConfirmNewEmailForm({ token }: { token: string }) {
  const t = useTranslations("auth");
  const [state, action, pending] = useActionState(confirmNewEmailAction, {});

  if (state.done) {
    return (
      <div className="flex flex-col items-start gap-4">
        <Alert variant="success" title={t("confirmNewEmail.done")} />
        <TextLink href={ROUTES.login}>{t("verify.goToLogin")}</TextLink>
      </div>
    );
  }

  return (
    <form action={action} className="flex flex-col gap-4">
      <FormError state={state} />
      <input type="hidden" name="token" value={token} />
      <Button type="submit" loading={pending}>
        {t("confirmNewEmail.submit")}
      </Button>
    </form>
  );
}
