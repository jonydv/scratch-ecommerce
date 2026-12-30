"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { parsePesos } from "@/features/catalog/values";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { api, errorCode } from "@/lib/api/client";
import { WEEKDAYS } from "./constants";

export async function updateLocalityAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const fee = text(form, "fee").trim();
  // Empty means "not decided yet" and zero means free delivery.
  const cents = fee === "" ? null : fee === "0" ? 0 : parsePesos(fee);
  if (cents === undefined) return { invalid: ["fee"] };

  const client = api(await readSessionToken(STAFF_COOKIE));
  const { error, response } = await client.PUT("/api/v1/staff/localities/{locality_id}", {
    params: { path: { locality_id: text(form, "localityId") } },
    body: {
      fee_cents: cents,
      weekdays: WEEKDAYS.filter((day) => form.has(`day${day}`)),
      is_active: form.has("isActive"),
    },
  });
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}
