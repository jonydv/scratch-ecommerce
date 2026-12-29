"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { clearSession, readSessionToken, saveSession, STAFF_COOKIE } from "@/features/auth/session";
import { type FormState } from "@/features/auth/form-state";
import { invalidFields, text } from "@/features/auth/validation";
import { api, errorCode } from "@/lib/api/client";
import { ROLES } from "./roles";
import { STAFF_ROUTES } from "./routes";

export type SignInState = FormState & { challengeId?: string };

export async function startSignInAction(_: SignInState, form: FormData): Promise<SignInState> {
  const values = { email: text(form, "email") };
  const invalid = invalidFields(form, ["email", "password"]);
  if (invalid) return { invalid, values };

  const { data, error } = await api().POST("/api/v1/staff/auth/challenges", {
    body: { email: values.email, password: text(form, "password") },
  });
  return data ? { challengeId: data.challenge_id } : { error: errorCode(error), values };
}

export async function finishSignInAction(state: SignInState, form: FormData): Promise<SignInState> {
  const { data, error } = await api().POST("/api/v1/staff/auth/sessions", {
    body: { challenge_id: text(form, "challengeId"), code: text(form, "code").trim() },
  });
  if (!data) {
    // Text that is not a code at all gets the same message as a wrong one.
    const code = errorCode(error);
    return { ...state, error: code === "VALIDATION_ERROR" ? "INVALID_CODE" : code };
  }
  await saveSession(data, STAFF_COOKIE);
  redirect(STAFF_ROUTES.home);
}

export async function staffLogoutAction(): Promise<void> {
  await api(await readSessionToken(STAFF_COOKIE)).DELETE("/api/v1/staff/auth/sessions/current");
  await clearSession(STAFF_COOKIE);
  redirect(STAFF_ROUTES.signIn);
}

export async function setRolesAction(_: FormState, form: FormData): Promise<FormState> {
  const { error, response } = await api(await readSessionToken(STAFF_COOKIE)).PUT(
    "/api/v1/staff/users/{user_id}/roles",
    {
      params: { path: { user_id: text(form, "userId") } },
      body: { roles: ROLES.filter((role) => form.has(role)) },
    },
  );
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  refresh();
  return response.ok ? { done: true } : { error: errorCode(error) };
}
