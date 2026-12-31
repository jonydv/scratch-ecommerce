"use server";

import { redirect } from "next/navigation";
import { text } from "@/features/auth/validation";
import { readLocality, saveLocality } from "./locality";
import { STORE_ROUTES } from "./routes";

/** Sent from the cart or, with the product it was chosen on, from a product page. */
export async function setLocalityAction(form: FormData): Promise<void> {
  const id = text(form, "localityId");
  const slug = text(form, "slug");
  const previous = await readLocality();
  if (id) await saveLocality(id);
  if (!slug) redirect(STORE_ROUTES.cart);

  const query = new URLSearchParams({ v: text(form, "variantId") });
  // Said out loud, because it also changes what is already in the cart.
  if (id && previous && previous !== id) query.set("cambio", "1");
  redirect(`${STORE_ROUTES.product(encodeURIComponent(slug))}?${query}`);
}
