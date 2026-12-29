/** What the forms share with their actions. Kept apart from zod, which stays on the server. */
import type { ErrorCode } from "@/lib/api/client";

export type Field = "fullName" | "email" | "newEmail" | "password" | "currentPassword";

export type FormState = {
  done?: boolean;
  error?: ErrorCode;
  invalid?: Partial<Record<Field, boolean>>;
  /** What the person typed, to fill the form again. Passwords are never sent back. */
  values?: { fullName?: string; email?: string };
};

const PASSWORD_ERRORS: ErrorCode[] = [
  "PASSWORD_TOO_SHORT",
  "PASSWORD_TOO_LONG",
  "PASSWORD_BREACHED",
];

/** These are shown next to the password field instead of above the form. */
export function isPasswordError(error: ErrorCode | undefined): boolean {
  return Boolean(error && PASSWORD_ERRORS.includes(error));
}
