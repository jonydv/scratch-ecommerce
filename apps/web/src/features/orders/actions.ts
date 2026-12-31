"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { ROUTES } from "@/features/auth/routes";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import { cartClient } from "@/features/cart/cookie";
import type { CatalogState } from "@/features/catalog/state";
import { formPoint } from "@/features/location/point";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { STORE_ROUTES } from "@/features/store/routes";
import { api, errorCode, SESSION_HEADER } from "@/lib/api/client";
import { fulfilled } from "./fulfilled";

export async function placeOrderAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const { client, headers } = await cartClient();
  const session = await readSessionToken();
  const { data, error } = await client.POST("/api/v1/store/orders", {
    params: { header: { ...headers, ...(session && { [SESSION_HEADER]: session }) } },
    body: {
      idempotency_key: text(form, "idempotencyKey"),
      expected_total_cents: Number(form.get("expectedTotal")),
      locality_id: text(form, "localityId"),
      email: text(form, "email"),
      full_name: text(form, "fullName"),
      phone: text(form, "phone"),
      street: text(form, "street"),
      number: text(form, "number"),
      reference: text(form, "reference"),
      available_until: text(form, "availableUntil") || null,
      save_address: form.get("saveAddress") === "on",
      ...formPoint(form),
    },
  });
  if (data) redirect(STORE_ROUTES.order(data.order_id, data.access_token));

  const code = errorCode(error);
  if (code === "SESSION_EXPIRED") redirect(ROUTES.login);
  if (code === "VALIDATION_ERROR") return { invalid: ["form"] };
  // Prices, stock or the cart changed: what is on screen is brought up to date.
  refresh();
  return { error: code };
}

export async function confirmOrderAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  const { error, response } = await client.POST("/api/v1/staff/orders/{order_id}/confirmation", {
    params: { path: { order_id: text(form, "orderId") } },
    body: { reason: text(form, "reason") },
  });
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

export async function fulfilmentStepAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  const params = { path: { order_id: text(form, "orderId") } };
  const reason = { reason: text(form, "reason") };
  switch (text(form, "step")) {
    case "preparation":
      return fulfilled(
        await client.POST("/api/v1/staff/orders/{order_id}/preparation", { params }),
      );
    case "dispatch":
      return fulfilled(await client.POST("/api/v1/staff/orders/{order_id}/dispatch", { params }));
    case "delivery":
      return fulfilled(
        await client.POST("/api/v1/staff/orders/{order_id}/delivery", {
          params,
          body: {
            receiver_name: text(form, "receiverName"),
            receiver_document: text(form, "receiverDocument"),
          },
        }),
      );
    case "failure":
      return fulfilled(
        await client.POST("/api/v1/staff/orders/{order_id}/failure", { params, body: reason }),
      );
    case "return":
      return fulfilled(
        await client.POST("/api/v1/staff/orders/{order_id}/return", { params, body: reason }),
      );
    default:
      return { invalid: ["form"] };
  }
}

export async function departAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  return fulfilled(
    await client.POST("/api/v1/staff/route/departure", {
      body: { order_ids: form.getAll("orderId").map(String) },
    }),
  );
}

export async function suspendRunAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const client = api(await readSessionToken(STAFF_COOKIE));
  return fulfilled(
    await client.POST("/api/v1/staff/route/suspension", {
      body: {
        day: text(form, "day"),
        new_day: text(form, "newDay") || null,
        note: text(form, "note"),
      },
    }),
  );
}
