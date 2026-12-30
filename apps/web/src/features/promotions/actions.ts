"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { parseInteger, parsePesos } from "@/features/catalog/values";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { api, errorCode } from "@/lib/api/client";

async function client() {
  return api(await readSessionToken(STAFF_COOKIE));
}

function result({ error, response }: { error?: unknown; response: Response }): CatalogState {
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

export async function createPromotionAction(
  _: CatalogState,
  form: FormData,
): Promise<CatalogState> {
  const kind = text(form, "kind") === "percent" ? "percent" : "fixed_price";
  const value =
    kind === "percent" ? parseInteger(text(form, "value")) : parsePesos(text(form, "value"));
  if (value === undefined) return { invalid: ["value"] };
  // "product:<id>" or "category:<id>", from a single list.
  const [scope, targetId] = text(form, "target").split(":");

  return result(
    await (
      await client()
    ).POST("/api/v1/staff/promotions", {
      body: {
        name: text(form, "name"),
        kind,
        value,
        scope: scope === "category" ? "category" : "product",
        target_id: targetId,
        first_day: text(form, "firstDay"),
        last_day: text(form, "lastDay"),
      },
    }),
  );
}

export async function endPromotionAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).POST("/api/v1/staff/promotions/{promotion_id}/end", {
      params: { path: { promotion_id: text(form, "promotionId") } },
    }),
  );
}
