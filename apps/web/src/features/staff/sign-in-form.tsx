"use client";

import { useTranslations } from "next-intl";
import { useActionState, useState } from "react";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { EmailField, FormError } from "@/features/auth/form-parts";
import { finishSignInAction, startSignInAction } from "./actions";

function CodeStep({ challengeId, onRestart }: { challengeId: string; onRestart: () => void }) {
  const t = useTranslations("staff.signIn");
  const [state, action, pending] = useActionState(finishSignInAction, {});

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      <input type="hidden" name="challengeId" value={challengeId} />
      <TextField
        label={t("code")}
        name="code"
        inputMode="numeric"
        autoComplete="one-time-code"
        description={t("codeHint")}
      />
      <Button type="submit" loading={pending}>
        {t("submit")}
      </Button>
      <Button variant="ghost" onClick={onRestart}>
        {t("restart")}
      </Button>
    </form>
  );
}

function Steps({ onRestart }: { onRestart: () => void }) {
  const t = useTranslations();
  const [state, action, pending] = useActionState(startSignInAction, {});

  if (state.challengeId) {
    return <CodeStep challengeId={state.challengeId} onRestart={onRestart} />;
  }

  return (
    <form action={action} noValidate className="flex flex-col gap-4">
      <FormError state={state} />
      <EmailField state={state} />
      <TextField
        label={t("auth.fields.password")}
        name="password"
        type="password"
        autoComplete="current-password"
        error={state.invalid?.password && t("auth.fields.passwordRequired")}
      />
      <Button type="submit" loading={pending}>
        {t("staff.signIn.continue")}
      </Button>
    </form>
  );
}

export function SignInForm() {
  const [attempt, setAttempt] = useState(0);
  return <Steps key={attempt} onRestart={() => setAttempt(attempt + 1)} />;
}
