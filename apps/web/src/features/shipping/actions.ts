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
  const from = text(form, "freeFrom").trim();
  const freeFrom = from === "" ? null : parsePesos(from);
  if (freeFrom === undefined) return { invalid: ["freeFrom"] };

  const client = api(await readSessionToken(STAFF_COOKIE));
  const { error, response } = await client.PUT("/api/v1/staff/localities/{locality_id}", {
    params: { path: { locality_id: text(form, "localityId") } },
    body: {
      fee_cents: cents,
      free_from_cents: freeFrom,
      weekdays: WEEKDAYS.filter((day) => form.has(`day${day}`)),
      is_active: form.has("isActive"),
    },
  });
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

function result({ error, response }: { error?: unknown; response: Response }): CatalogState {
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

export async function addClosureAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  return result(
    await client.POST("/api/v1/staff/delivery-closures", {
      body: { day: text(form, "day"), note: text(form, "note") },
    }),
  );
}

export async function removeClosureAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  return result(
    await client.DELETE("/api/v1/staff/delivery-closures/{closure_id}", {
      params: { path: { closure_id: text(form, "closureId") } },
    }),
  );
}
