import { z } from "zod";
import type { ErrorCode } from "@/lib/api/client";

export type Field = "fullName" | "email" | "newEmail" | "password" | "currentPassword";

export type FormState = {
  done?: boolean;
  error?: ErrorCode;
  invalid?: Partial<Record<Field, boolean>>;
  /** What the person typed, to fill the form again. Passwords are never sent back. */
  values?: { fullName?: string; email?: string };
};

const SCHEMAS: Record<Field, z.ZodType> = {
  fullName: z.string().trim().min(1).max(120),
  email: z.email(),
  newEmail: z.email(),
  password: z.string().min(1),
  currentPassword: z.string().min(1),
};

export function text(form: FormData, name: string): string {
  const value = form.get(name);
  return typeof value === "string" ? value : "";
}

/** Which of the given fields are empty or malformed. The API checks everything again. */
export function invalidFields(form: FormData, fields: Field[]): FormState["invalid"] {
  const invalid = fields.filter((field) => !SCHEMAS[field].safeParse(text(form, field)).success);
  if (!invalid.length) return undefined;
  return Object.fromEntries(invalid.map((field) => [field, true]));
}

const PASSWORD_ERRORS: ErrorCode[] = [
  "PASSWORD_TOO_SHORT",
  "PASSWORD_TOO_LONG",
  "PASSWORD_BREACHED",
];

/** These are shown next to the password field instead of above the form. */
export function isPasswordError(error: ErrorCode | undefined): boolean {
  return Boolean(error && PASSWORD_ERRORS.includes(error));
}
