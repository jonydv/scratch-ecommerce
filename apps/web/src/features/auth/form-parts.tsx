"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { Alert } from "@/components/ui/alert";
import { TextField } from "@/components/ui/text-field";
import { type FormState, isPasswordError } from "./validation";

/** Errors about the whole form. Password policy errors go next to their field instead. */
export function FormError({ state }: { state: FormState }) {
  const t = useTranslations("errors");

  if (!state.error || isPasswordError(state.error)) return null;
  return <Alert variant="danger" title={t(state.error)} />;
}

export function EmailField({ state }: { state: FormState }) {
  const t = useTranslations("auth.fields");

  return (
    <TextField
      label={t("email")}
      name="email"
      type="email"
      autoComplete="email"
      defaultValue={state.values?.email}
      error={state.invalid?.email && t("emailInvalid")}
    />
  );
}

export function NewPasswordField({ state, label }: { state: FormState; label?: ReactNode }) {
  const t = useTranslations("auth.fields");
  const errors = useTranslations("errors");
  const policyError = isPasswordError(state.error) ? errors(state.error!) : undefined;

  return (
    <TextField
      label={label ?? t("password")}
      name="password"
      type="password"
      autoComplete="new-password"
      description={t("passwordHint")}
      error={state.invalid?.password ? t("passwordRequired") : policyError}
    />
  );
}
