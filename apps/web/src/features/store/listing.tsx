import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { Pagination } from "@/components/ui/pagination";
import { getProducts } from "./data";
import { ProductGrid } from "./product-grid";

type Props = { path: string; category?: string; q?: string; before?: string };

/** One page of products, for the whole catalogue, a category or a search. */
export async function Listing({ path, category, q, before }: Props) {
  const page = await getProducts({ category, q, before });
  const t = await getTranslations("store");
  if (!page) return <Alert variant="danger" title={t("unavailable")} />;
  if (!page.items.length) return <p>{q ? t("noResults", { text: q }) : t("empty")}</p>;

  const next = new URLSearchParams({ ...(q && { q }), before: page.next_cursor ?? "" });
  return (
    <>
      <ProductGrid products={page.items} />
      <Pagination nextHref={page.next_cursor ? `${path}?${next}` : undefined} />
    </>
  );
}
