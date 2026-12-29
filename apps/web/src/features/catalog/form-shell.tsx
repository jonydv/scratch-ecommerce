"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, type ReactNode, startTransition, useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import type { CatalogState } from "./state";

type Action = (state: CatalogState, form: FormData) => Promise<CatalogState>;

type Props = {
  action: Action;
  submit: string;
  variant?: "primary" | "secondary";
  /** Hidden fields that say what is being changed. */
  ids?: Record<string, string>;
  children: (state: CatalogState) => ReactNode;
};

/**
 * React empties a form after its action. Sending it from here keeps what was typed,
 * so that a mistake can be corrected. Without JavaScript the action still works.
 */
export function CatalogForm({ action, submit, variant, ids = {}, children }: Props) {
  const [state, send, pending] = useActionState(action, {});

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    startTransition(() => send(data));
  }

  return (
    <form action={send} onSubmit={onSubmit} className="flex flex-col items-start gap-4">
      {Object.entries(ids).map(([name, value]) => (
        <input key={name} type="hidden" name={name} value={value} />
      ))}
      {children(state)}
      <Outcome state={state} />
      <Button type="submit" variant={variant} loading={pending}>
        {submit}
      </Button>
    </form>
  );
}

export function Outcome({ state }: { state: CatalogState }) {
  const t = useTranslations("catalog");
  const errors = useTranslations("errors");

  if (state.error) return <Alert variant="danger" title={errors(state.error)} />;
  if (state.invalid) return <Alert variant="danger" title={t("invalid")} />;
  return state.done ? <Alert variant="success" title={t("saved")} /> : null;
}
