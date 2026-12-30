import "server-only";
import { cookies } from "next/headers";
import { api } from "@/lib/api/client";
import { parseEnv } from "@/lib/env";

const CART_COOKIE = "cart";
export const CART_HEADER = "x-cart-token";
const KEPT_SECONDS = 60 * 60 * 24 * 30;

export async function readCartToken(): Promise<string> {
  return (await cookies()).get(CART_COOKIE)?.value ?? "";
}

/** Only server actions can call this: cookies cannot be set while rendering. */
export async function saveCartToken(token: string): Promise<void> {
  (await cookies()).set(CART_COOKIE, token, {
    httpOnly: true,
    secure: parseEnv(process.env).APP_ENV !== "local",
    sameSite: "lax",
    path: "/",
    maxAge: KEPT_SECONDS,
  });
}

export async function cartClient() {
  const token = await readCartToken();
  return { client: api(), headers: { [CART_HEADER]: token } };
}
