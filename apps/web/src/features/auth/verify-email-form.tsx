"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { verifyEmailAction } from "./actions";
import { FormError } from "./form-parts";
import { ROUTES } from "./routes";

export function VerifyEmailForm({ token }: { token: string }) {
  const t = useTranslations("auth.verify");
  const [state, action, pending] = useActionState(verifyEmailAction, {});

  if (state.done) {
    return (
      <div className="flex flex-col items-start gap-4">
        <Alert variant="success" title={t("done")} />
        <TextLink href={ROUTES.login}>{t("goToLogin")}</TextLink>
      </div>
    );
  }

  return (
    <form action={action} className="flex flex-col gap-4">
      <FormError state={state} />
      <input type="hidden" name="token" value={token} />
      <Button type="submit" loading={pending}>
        {t("submit")}
      </Button>
      {state.error && <TextLink href={ROUTES.login}>{t("goToLogin")}</TextLink>}
    </form>
  );
}
