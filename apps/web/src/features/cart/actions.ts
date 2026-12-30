"use server";

import { redirect } from "next/navigation";
import { text } from "@/features/auth/validation";
import { STORE_ROUTES } from "@/features/store/routes";
import { errorCode } from "@/lib/api/client";
import { cartClient, saveCartToken } from "./cookie";

function backToCart(error?: unknown): never {
  redirect(error ? `${STORE_ROUTES.cart}?error=${errorCode(error)}` : STORE_ROUTES.cart);
}

export async function addToCartAction(form: FormData): Promise<void> {
  const { client, headers } = await cartClient();
  const { data, error } = await client.POST("/api/v1/cart/items", {
    params: { header: headers },
    body: { variant_id: text(form, "variantId"), quantity: 1 },
  });
  if (data) await saveCartToken(data.token);
  backToCart(error);
}

export async function setQuantityAction(form: FormData): Promise<void> {
  const { client, headers } = await cartClient();
  const { error, response } = await client.PUT("/api/v1/cart/items/{variant_id}", {
    params: { header: headers, path: { variant_id: text(form, "variantId") } },
    // The "remove" button sends zero, whatever the field says.
    body: { quantity: Number(form.get("remove") ?? form.get("quantity")) },
  });
  backToCart(response.ok ? undefined : error);
}
