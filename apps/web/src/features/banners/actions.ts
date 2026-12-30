"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import type { CatalogState } from "@/features/catalog/state";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { api, errorCode } from "@/lib/api/client";
import { MAX_BANNER_UPLOAD_BYTES } from "./constants";

async function client() {
  return api(await readSessionToken(STAFF_COOKIE));
}

function result({ error, response }: { error?: unknown; response: Response }): CatalogState {
  if (errorCode(error) === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  if (errorCode(error) === "VALIDATION_ERROR") return { invalid: ["form"] };
  if (!response.ok) return { error: errorCode(error) };
  refresh();
  return { done: true };
}

const bannerTexts = (form: FormData) => ({
  title: text(form, "title"),
  button: text(form, "button"),
  link: text(form, "link"),
  alt_text: text(form, "altText"),
  first_day: text(form, "firstDay") || null,
  last_day: text(form, "lastDay") || null,
});

const bannerPath = (form: FormData) => ({ path: { banner_id: text(form, "bannerId") } });

export async function addBannerAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const upload = new FormData();
  let size = 0;
  for (const name of ["wide", "narrow"]) {
    const file = form.get(name);
    if (file instanceof File && file.size > 0) {
      upload.set(name, file);
      size += file.size;
    }
  }
  if (size > MAX_BANNER_UPLOAD_BYTES) return { error: "INVALID_IMAGE" };
  for (const [name, value] of Object.entries(bannerTexts(form))) {
    if (value) upload.set(name, value);
  }

  return result(
    await (
      await client()
    ).POST("/api/v1/staff/banners", {
      // The types describe the fields; what travels is the multipart form itself.
      body: { wide: "", title: "", button: "", link: "", alt_text: "" },
      bodySerializer: () => upload,
    }),
  );
}

export async function updateBannerAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/banners/{banner_id}", {
      params: bannerPath(form),
      body: bannerTexts(form),
    }),
  );
}

export async function moveBannerAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).POST("/api/v1/staff/banners/{banner_id}/up", { params: bannerPath(form) }),
  );
}

export async function removeBannerAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).DELETE("/api/v1/staff/banners/{banner_id}", { params: bannerPath(form) }),
  );
}
