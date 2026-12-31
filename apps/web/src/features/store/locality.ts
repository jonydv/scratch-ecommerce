import "server-only";
import { cookies } from "next/headers";
import { readSessionToken } from "@/features/auth/session";
import type { components } from "@/lib/api/schema";
import { api } from "@/lib/api/client";
import { parseEnv } from "@/lib/env";

/** Where this visitor wants their purchase. One for the whole cart. */
const LOCALITY_COOKIE = "locality";
const KEPT_SECONDS = 60 * 60 * 24 * 30;

export type DeliveryOption = components["schemas"]["DeliveryOptionOut"];

export async function readLocality(): Promise<string | undefined> {
  return (await cookies()).get(LOCALITY_COOKIE)?.value;
}

/** Only server actions can call this: cookies cannot be set while rendering. */
export async function saveLocality(id: string): Promise<void> {
  (await cookies()).set(LOCALITY_COOKIE, id, {
    httpOnly: true,
    secure: parseEnv(process.env).APP_ENV !== "local",
    sameSite: "lax",
    path: "/",
    maxAge: KEPT_SECONDS,
  });
}

/** The one chosen or, for a customer who has not chosen, that of their first saved address. */
export async function chosenLocality(
  options: DeliveryOption[],
): Promise<DeliveryOption | undefined> {
  const find = (id?: string) => options.find((option) => option.id === id);
  const chosen = find(await readLocality());
  if (chosen) return chosen;
  const token = await readSessionToken();
  if (!token) return undefined;
  const { data } = await api(token).GET("/api/v1/users/me/addresses");
  return find(data?.[0]?.locality_id);
}
