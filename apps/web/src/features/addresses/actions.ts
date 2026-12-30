"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { ROUTES } from "@/features/auth/routes";
import { readSessionToken } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { formPoint } from "@/features/location/point";
import { api, errorCode } from "@/lib/api/client";

function result({ error, response }: { error?: unknown; response: Response }): CatalogState {
  if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
  if (errorCode(error) === "VALIDATION_ERROR") return { invalid: ["form"] };
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

export async function addAddressAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await api(await readSessionToken()).POST("/api/v1/users/me/addresses", {
      body: {
        locality_id: text(form, "localityId"),
        street: text(form, "street"),
        number: text(form, "number"),
        reference: text(form, "reference"),
        phone: text(form, "phone"),
        ...formPoint(form),
      },
    }),
  );
}

export async function removeAddressAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await api(await readSessionToken()).DELETE("/api/v1/users/me/addresses/{address_id}", {
      params: { path: { address_id: text(form, "addressId") } },
    }),
  );
}
