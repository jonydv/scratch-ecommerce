import type { components } from "@/lib/api/schema";

export type Sort = components["schemas"]["ProductSort"];
export const SORTS = ["newest", "price_asc", "price_desc"] as const satisfies readonly Sort[];

// What the address says, in Spanish because people read it.
export const FILTER_PARAMS = { sort: "orden", onSale: "oferta", inStock: "stock" } as const;

export type Filters = { sort: Sort; onSale: boolean; inStock: boolean };

type Params = Record<string, string | string[] | undefined>;

export function parseFilters(params: Params): Filters {
  const sort = params[FILTER_PARAMS.sort];
  return {
    sort: SORTS.find((known) => known === sort) ?? "newest",
    onSale: params[FILTER_PARAMS.onSale] !== undefined,
    inStock: params[FILTER_PARAMS.inStock] !== undefined,
  };
}

/** The same filters, to keep them in the link of the next page. */
export function filterParams({ sort, onSale, inStock }: Filters): Record<string, string> {
  return {
    ...(sort !== "newest" && { [FILTER_PARAMS.sort]: sort }),
    ...(onSale && { [FILTER_PARAMS.onSale]: "1" }),
    ...(inStock && { [FILTER_PARAMS.inStock]: "1" }),
  };
}
