import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import type { CatalogState } from "@/features/catalog/state";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { errorCode } from "@/lib/api/client";

/** What a step of the backoffice leaves on screen. */
export function fulfilled({
  error,
  response,
}: {
  error?: unknown;
  response: Response;
}): CatalogState {
  const code = errorCode(error);
  if (code === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (code === "VALIDATION_ERROR") return { invalid: ["form"] };
  // Someone else may have moved the order: the list is brought up to date either way.
  refresh();
  return response.ok ? { done: true } : { error: code };
}
