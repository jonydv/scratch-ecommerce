import { z } from "zod";
import type { Field, FormState } from "./form-state";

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
