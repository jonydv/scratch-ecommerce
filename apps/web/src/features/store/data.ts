import "server-only";
import { connection } from "next/server";
import type { components } from "@/lib/api/schema";
import { api } from "@/lib/api/client";

export type ProductSummary = components["schemas"]["StoreProductSummaryOut"];
export type StoreProduct = components["schemas"]["StoreProductOut"];
export type StoreVariant = components["schemas"]["StoreVariantOut"];

/** Read on each request, never while building. Undefined when the API does not answer. */
async function atRequest<T>(call: () => Promise<{ data?: T }>): Promise<T | undefined> {
  await connection();
  try {
    return (await call()).data;
  } catch {
    return undefined;
  }
}

export function getCategories() {
  return atRequest(() => api().GET("/api/v1/store/categories"));
}

export function getProducts(query: {
  category?: string;
  q?: string;
  before?: string;
  featured?: boolean;
  on_sale?: boolean;
  in_stock?: boolean;
  sort?: components["schemas"]["ProductSort"];
}) {
  return atRequest(() => api().GET("/api/v1/store/products", { params: { query } }));
}

export function getProduct(slug: string) {
  return atRequest(() =>
    api().GET("/api/v1/store/products/{slug}", { params: { path: { slug } } }),
  );
}

export function getDeliveryOptions() {
  return atRequest(() => api().GET("/api/v1/store/delivery-options"));
}
