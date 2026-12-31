"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, startTransition, useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { TextField } from "@/components/ui/text-field";
import { TextareaField } from "@/components/ui/textarea-field";
import { requestReturnAction } from "./actions";

export function RequestForm() {
  const t = useTranslations("returns");
  const errors = useTranslations("errors");
  const [state, send, pending] = useActionState(requestReturnAction, {});

  // Sent from here so that what was typed stays, to correct a mistake.
  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    startTransition(() => send(data));
  }

  if (state.number) {
    return (
      <Alert variant="success" title={t("done", { number: state.number })}>
        {t("doneDetail")}
      </Alert>
    );
  }

  return (
    <form action={send} onSubmit={onSubmit} className="flex flex-col gap-4">
      <TextField
        label={t("orderNumber")}
        description={t("orderNumberHint")}
        name="orderNumber"
        autoCapitalize="characters"
        maxLength={20}
        required
      />
      <TextField label={t("email")} name="email" type="email" autoComplete="email" required />
      <TextareaField label={t("reason")} name="reason" rows={3} maxLength={300} />
      {state.error && (
        <Alert
          variant="danger"
          title={state.error === "NOT_FOUND" ? t("notFound") : errors(state.error)}
        />
      )}
      <Button type="submit" loading={pending}>
        {t("submit")}
      </Button>
    </form>
  );
}
