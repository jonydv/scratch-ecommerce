"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { api, errorCode } from "@/lib/api/client";

export async function removeFromWaitingListAction(
  _: CatalogState,
  form: FormData,
): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  const { error, response } = await client.DELETE("/api/v1/staff/waiting-list/{entry_id}", {
    params: { path: { entry_id: text(form, "entryId") } },
  });
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}
