"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { api, errorCode } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

async function client() {
  return api(await readSessionToken(STAFF_COOKIE));
}

function result({ error, response }: { error?: unknown; response: Response }): CatalogState {
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

export async function updatePageAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/pages/{slug}", {
      params: { path: { slug: text(form, "slug") as components["schemas"]["PageSlug"] } },
      body: {
        title: text(form, "title"),
        body: text(form, "body"),
        is_published: form.has("isPublished"),
      },
    }),
  );
}

export async function updateNoticeAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/notice", {
      body: {
        text: text(form, "text"),
        link: text(form, "link"),
        first_day: text(form, "firstDay") || null,
        last_day: text(form, "lastDay") || null,
      },
    }),
  );
}
