"use client";

import { useTranslations } from "next-intl";
import { useActionState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { FormError } from "@/features/auth/form-parts";
import { setRolesAction } from "./actions";
import { type Role, ROLES } from "./roles";

type Props = { userId: string; name: string; roles: Role[] };

export function RolesForm({ userId, name, roles }: Props) {
  const t = useTranslations("staff");
  const [state, action, pending] = useActionState(setRolesAction, {});

  return (
    <form action={action} className="flex flex-col items-start gap-2">
      <input type="hidden" name="userId" value={userId} />
      {/* Remounted when the roles change, to take the new values. */}
      <fieldset key={roles.join()} className="flex flex-wrap gap-x-6">
        <legend className="text-sm font-medium">{t("users.rolesOf", { name })}</legend>
        {ROLES.map((role) => (
          <Checkbox
            key={role}
            name={role}
            label={t(`roles.${role}`)}
            defaultChecked={roles.includes(role)}
          />
        ))}
      </fieldset>
      <FormError state={state} />
      {state.done && <Alert variant="success" title={t("users.saved")} />}
      <Button type="submit" variant="secondary" loading={pending}>
        {t("users.save")}
      </Button>
    </form>
  );
}
