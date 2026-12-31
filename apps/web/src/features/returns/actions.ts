"use server";

import { refresh } from "next/cache";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { fulfilled } from "@/features/orders/fulfilled";
import { api, errorCode } from "@/lib/api/client";
import type { ReturnState } from "./state";

/** From the public form, with the number and the email. */
export async function requestReturnAction(_: ReturnState, form: FormData): Promise<ReturnState> {
  const { data, error } = await api().POST("/api/v1/store/returns", {
    body: {
      order_number: text(form, "orderNumber"),
      email: text(form, "email"),
      reason: text(form, "reason"),
    },
  });
  return data ? { number: data.number } : { error: errorCode(error) };
}

/** From the order page, whose link already says which order it is. */
export async function requestOrderReturnAction(
  _: CatalogState,
  form: FormData,
): Promise<CatalogState> {
  const { error, response } = await api().POST("/api/v1/store/orders/{order_id}/return", {
    params: {
      path: { order_id: text(form, "orderId") },
      header: { "x-order-token": text(form, "token") },
    },
    body: { reason: text(form, "reason") },
  });
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

export async function returnStepAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  const params = { path: { return_id: text(form, "returnId") } };
  const note = { note: text(form, "note") };
  switch (text(form, "step")) {
    case "pickup":
      return fulfilled(await client.POST("/api/v1/staff/returns/{return_id}/pickup", { params }));
    case "pickup-failure":
      return fulfilled(
        await client.POST("/api/v1/staff/returns/{return_id}/pickup-failure", {
          params,
          body: note,
        }),
      );
    case "inspection":
      return fulfilled(
        await client.POST("/api/v1/staff/returns/{return_id}/inspection", {
          params,
          body: { ...note, damaged: form.get("condition") === "damaged" },
        }),
      );
    case "closure":
      return fulfilled(
        await client.POST("/api/v1/staff/returns/{return_id}/closure", { params, body: note }),
      );
    case "talo-refund":
      return fulfilled(
        await client.POST("/api/v1/staff/returns/{return_id}/talo-refund", { params }),
      );
    case "refund":
      return fulfilled(
        await client.POST("/api/v1/staff/returns/{return_id}/refund", { params, body: note }),
      );
    default:
      return { invalid: ["form"] };
  }
}

export async function startExchangeAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  // The field says both which line and what for.
  const [item_id, variant_id] = text(form, "change").split("|");
  return fulfilled(
    await client.POST("/api/v1/staff/orders/{order_id}/exchange", {
      params: { path: { order_id: text(form, "orderId") } },
      body: { item_id, variant_id, quantity: Number(text(form, "quantity") || 1) },
    }),
  );
}

export async function exchangeStepAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  const params = { path: { exchange_id: text(form, "exchangeId") } };
  const note = { note: text(form, "note") };
  switch (text(form, "step")) {
    case "handover":
      return fulfilled(
        await client.POST("/api/v1/staff/exchanges/{exchange_id}/handover", { params }),
      );
    case "visit-failure":
      return fulfilled(
        await client.POST("/api/v1/staff/exchanges/{exchange_id}/visit-failure", {
          params,
          body: note,
        }),
      );
    case "inspection":
      return fulfilled(
        await client.POST("/api/v1/staff/exchanges/{exchange_id}/inspection", {
          params,
          body: { ...note, damaged: form.get("condition") === "damaged" },
        }),
      );
    case "cancellation":
      return fulfilled(
        await client.POST("/api/v1/staff/exchanges/{exchange_id}/cancellation", {
          params,
          body: note,
        }),
      );
    default:
      return { invalid: ["form"] };
  }
}
