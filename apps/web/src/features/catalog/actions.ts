"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { text } from "@/features/auth/validation";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { api, errorCode } from "@/lib/api/client";
import { MAX_OPTIONS, MEASURES, STOCK_REASONS } from "./constants";
import type { CatalogState } from "./state";
import { parseInteger, parseList, parsePesos } from "./values";

async function client() {
  return api(await readSessionToken(STAFF_COOKIE));
}

function failure(error: unknown): CatalogState {
  const code = errorCode(error);
  if (code === "SESSION_EXPIRED") redirect(STAFF_ROUTES.signIn);
  return { error: code };
}

/** Shows the saved data, or says why nothing was saved. */
function result({ error, response }: { error?: unknown; response: Response }): CatalogState {
  if (!response.ok) return failure(error);
  refresh();
  return { done: true };
}

function productData(form: FormData) {
  return {
    name: text(form, "name"),
    description: text(form, "description"),
    brand: text(form, "brand"),
    category_id: text(form, "categoryId") || null,
    size_guide: text(form, "sizeGuide"),
    is_featured: form.has("isFeatured"),
  };
}

export async function createCategoryAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).POST("/api/v1/staff/categories", {
      body: { name: text(form, "name"), requires_size_guide: form.has("requiresSizeGuide") },
    }),
  );
}

export async function createProductAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const options = Array.from({ length: MAX_OPTIONS }, (_, index) => ({
    name: text(form, `optionName${index}`).trim(),
    values: parseList(text(form, `optionValues${index}`)),
  })).filter((option) => option.name && option.values.length);

  const { data, error } = await (
    await client()
  ).POST("/api/v1/staff/products", {
    body: { ...productData(form), options },
  });
  if (!data) return failure(error);
  redirect(STAFF_ROUTES.product(data.id));
}

export async function updateProductAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/products/{product_id}", {
      params: { path: { product_id: text(form, "productId") } },
      body: productData(form),
    }),
  );
}

export async function updateVariantAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const invalid: string[] = [];
  /** Empty stays empty; anything else has to be understood. */
  function optional(name: string, parse: (value: string) => number | undefined): number | null {
    const value = text(form, name).trim();
    const parsed = value ? parse(value) : null;
    if (parsed === undefined) invalid.push(name);
    return parsed ?? null;
  }

  const price = optional("price", parsePesos);
  const measures = Object.fromEntries(
    MEASURES.map((name) => [name, optional(name, parseInteger)]),
  ) as Record<(typeof MEASURES)[number], number | null>;
  if (invalid.length) return { invalid };

  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/products/{product_id}/variants/{variant_id}", {
      params: {
        path: { product_id: text(form, "productId"), variant_id: text(form, "variantId") },
      },
      body: {
        sku: text(form, "sku"),
        barcode: text(form, "barcode"),
        price_cents: price,
        is_active: form.has("isActive"),
        ...measures,
      },
    }),
  );
}

export async function moveStockAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  const quantity = parseInteger(text(form, "quantity"));
  const reason = STOCK_REASONS.find((value) => value === text(form, "reason"));
  if (quantity === undefined || !reason) return { invalid: ["quantity"] };

  return result(
    await (
      await client()
    ).POST("/api/v1/staff/products/{product_id}/variants/{variant_id}/stock-movements", {
      params: {
        path: { product_id: text(form, "productId"), variant_id: text(form, "variantId") },
      },
      body: { quantity, reason },
    }),
  );
}

export async function setStatusAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/products/{product_id}/status", {
      params: { path: { product_id: text(form, "productId") } },
      body: { status: text(form, "status") as "draft" | "published" | "archived" },
    }),
  );
}

export async function addPhotoAction(form: FormData): Promise<CatalogState> {
  const upload = new FormData();
  upload.set("file", form.get("file") as File);
  upload.set("color", text(form, "color"));

  return result(
    await (
      await client()
    ).POST("/api/v1/staff/products/{product_id}/images", {
      params: { path: { product_id: text(form, "productId") } },
      // The types describe the fields; what travels is the multipart form itself.
      body: { file: "", color: "" },
      bodySerializer: () => upload,
    }),
  );
}

export async function removePhotoAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).DELETE("/api/v1/staff/products/{product_id}/images/{image_id}", {
      params: {
        path: { product_id: text(form, "productId"), image_id: text(form, "imageId") },
      },
    }),
  );
}

const categoryPath = (form: FormData) => ({ path: { category_id: text(form, "categoryId") } });

export async function moveCategoryAction(_: CatalogState, form: FormData): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).POST("/api/v1/staff/categories/{category_id}/up", { params: categoryPath(form) }),
  );
}

export async function reorderCategoriesAction(ids: string[]): Promise<CatalogState> {
  return result(await (await client()).PUT("/api/v1/staff/categories/order", { body: { ids } }));
}

export async function setCategoryImageAction(form: FormData): Promise<CatalogState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { invalid: ["file"] };
  const upload = new FormData();
  upload.set("file", file);

  return result(
    await (
      await client()
    ).PUT("/api/v1/staff/categories/{category_id}/image", {
      params: categoryPath(form),
      // The types describe the fields; what travels is the multipart form itself.
      body: { file: "" },
      bodySerializer: () => upload,
    }),
  );
}

export async function removeCategoryImageAction(
  _: CatalogState,
  form: FormData,
): Promise<CatalogState> {
  return result(
    await (
      await client()
    ).DELETE("/api/v1/staff/categories/{category_id}/image", { params: categoryPath(form) }),
  );
}
