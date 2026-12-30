import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { Pagination } from "@/components/ui/pagination";
import { getProducts } from "./data";
import { FilterForm } from "./filter-form";
import { filterParams, type Filters } from "./filters";
import { ProductGrid } from "./product-grid";

type Props = { path: string; category?: string; q?: string; before?: string; filters: Filters };

/** One page of products, for the whole catalogue, a category or a search. */
export async function Listing({ path, category, q, before, filters }: Props) {
  const { sort, onSale, inStock } = filters;
  const page = await getProducts({
    category,
    q,
    before,
    sort,
    on_sale: onSale,
    in_stock: inStock,
  });
  const t = await getTranslations("store");
  if (!page) return <Alert variant="danger" title={t("unavailable")} />;

  const filtered = onSale || inStock;
  const empty = q ? t("noResults", { text: q }) : filtered ? t("noMatch") : t("empty");
  const next = new URLSearchParams({
    ...(q && { q }),
    ...filterParams(filters),
    before: page.next_cursor ?? "",
  });
  return (
    <>
      <FilterForm path={path} q={q} filters={filters} />
      {page.items.length ? <ProductGrid products={page.items} /> : <p>{empty}</p>}
      <Pagination nextHref={page.next_cursor ? `${path}?${next}` : undefined} />
    </>
  );
}
