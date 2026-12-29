"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { api, errorCode } from "@/lib/api/client";
import { GOOGLE_LINK_COOKIE } from "./google-cookies";
import { ROUTES } from "./routes";
import { clearSession, readSessionToken, saveSession } from "./session";
import { type FormState } from "./form-state";
import { invalidFields, text } from "./validation";

export async function registerAction(_: FormState, form: FormData): Promise<FormState> {
  const values = { fullName: text(form, "fullName"), email: text(form, "email") };
  const invalid = invalidFields(form, ["fullName", "email", "password"]);
  if (invalid) return { invalid, values };

  const { error } = await api().POST("/api/v1/auth/registrations", {
    body: { full_name: values.fullName, email: values.email, password: text(form, "password") },
  });
  return error ? { error: errorCode(error), values } : { done: true, values };
}

export async function loginAction(_: FormState, form: FormData): Promise<FormState> {
  const values = { email: text(form, "email") };
  const invalid = invalidFields(form, ["email", "password"]);
  if (invalid) return { invalid, values };

  const { data, error } = await api().POST("/api/v1/auth/sessions", {
    body: { email: values.email, password: text(form, "password") },
  });
  if (!data) return { error: errorCode(error), values };

  await saveSession(data);
  redirect(ROUTES.account);
}

export async function resendVerificationAction(_: FormState, form: FormData): Promise<FormState> {
  const { error } = await api().POST("/api/v1/auth/verification-emails", {
    body: { email: text(form, "email") },
  });
  return error ? { error: errorCode(error) } : { done: true };
}

/** A button press, not the page visit: mail scanners open links on their own. */
export async function verifyEmailAction(_: FormState, form: FormData): Promise<FormState> {
  const { error, response } = await api().POST("/api/v1/auth/email-verifications", {
    body: { token: text(form, "token") },
  });
  return response.ok ? { done: true } : { error: errorCode(error) };
}

export async function forgotPasswordAction(_: FormState, form: FormData): Promise<FormState> {
  const values = { email: text(form, "email") };
  const invalid = invalidFields(form, ["email"]);
  if (invalid) return { invalid, values };

  const { error } = await api().POST("/api/v1/auth/password-reset-requests", {
    body: { email: values.email },
  });
  return error ? { error: errorCode(error), values } : { done: true, values };
}

export async function resetPasswordAction(_: FormState, form: FormData): Promise<FormState> {
  const invalid = invalidFields(form, ["password"]);
  if (invalid) return { invalid };

  const { data, error } = await api().POST("/api/v1/auth/password-resets", {
    body: { token: text(form, "token"), password: text(form, "password") },
  });
  if (!data) return { error: errorCode(error) };

  await saveSession(data);
  redirect(ROUTES.account);
}

export async function changePasswordAction(_: FormState, form: FormData): Promise<FormState> {
  const invalid = invalidFields(form, ["currentPassword", "password"]);
  if (invalid) return { invalid };

  const { error, response } = await api(await readSessionToken()).POST(
    "/api/v1/auth/password-changes",
    {
      body: {
        current_password: text(form, "currentPassword"),
        new_password: text(form, "password"),
      },
    },
  );
  if (response.ok) return { done: true };
  if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
  return { error: errorCode(error) };
}

export async function logoutAction(): Promise<void> {
  await api(await readSessionToken()).DELETE("/api/v1/auth/sessions/current");
  await clearSession();
  redirect(ROUTES.login);
}

export async function changeEmailAction(_: FormState, form: FormData): Promise<FormState> {
  const invalid = invalidFields(form, ["newEmail", "currentPassword"]);
  if (invalid) return { invalid, values: { email: text(form, "newEmail") } };

  const { error, response } = await api(await readSessionToken()).POST(
    "/api/v1/auth/email-change-requests",
    { body: { new_email: text(form, "newEmail"), password: text(form, "currentPassword") } },
  );
  const values = { email: text(form, "newEmail") };
  if (response.ok) return { done: true, values };
  if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
  return { error: errorCode(error), values };
}

export async function confirmNewEmailAction(_: FormState, form: FormData): Promise<FormState> {
  const { error, response } = await api().POST("/api/v1/auth/email-changes", {
    body: { token: text(form, "token") },
  });
  if (!response.ok) return { error: errorCode(error) };
  // The API closed every session.
  await clearSession();
  return { done: true };
}

export async function closeAccountAction(_: FormState, form: FormData): Promise<FormState> {
  const invalid = invalidFields(form, ["currentPassword"]);
  if (invalid) return { invalid };

  const { error, response } = await api(await readSessionToken()).POST(
    "/api/v1/auth/account-closures",
    { body: { password: text(form, "currentPassword") } },
  );
  if (!response.ok) {
    if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
    return { error: errorCode(error) };
  }
  await clearSession();
  return { done: true };
}

export async function linkGoogleAction(_: FormState, form: FormData): Promise<FormState> {
  const invalid = invalidFields(form, ["currentPassword"]);
  if (invalid) return { invalid };

  const token = (await cookies()).get(GOOGLE_LINK_COOKIE)?.value;
  if (!token) return { error: "INVALID_OR_EXPIRED_LINK" };

  const { data, error } = await api().POST("/api/v1/auth/google/links", {
    body: { token, password: text(form, "currentPassword") },
  });
  if (!data) return { error: errorCode(error) };

  await saveSession(data);
  redirect(ROUTES.account);
}
