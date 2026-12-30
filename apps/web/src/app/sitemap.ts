import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { STORE_ROUTES } from "@/features/store/routes";
import { api } from "@/lib/api/client";

// Enough for the 200 products the store is designed for.
const MAX_PAGES = 20;

/** The addresses that search engines should know. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  await connection();
  const base = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
  const client = api();
  const { data: site } = await client.GET("/api/v1/store/site");
  const { data: categories } = await client.GET("/api/v1/store/categories");

  const products: string[] = [];
  let before: string | undefined;
  for (let page = 0; page < MAX_PAGES; page += 1) {
    const { data } = await client.GET("/api/v1/store/products", { params: { query: { before } } });
    products.push(...(data?.items.map((product) => STORE_ROUTES.product(product.slug)) ?? []));
    if (!data?.next_cursor) break;
    before = data.next_cursor;
  }

  return [
    STORE_ROUTES.home,
    STORE_ROUTES.products,
    ...(categories?.map((category) => STORE_ROUTES.category(category.slug)) ?? []),
    ...products,
    ...(site?.pages.map((page) => `/info/${page.slug}`) ?? []),
  ].map((path) => ({ url: new URL(path, base).toString() }));
}
