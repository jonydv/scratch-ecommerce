import { getTranslations } from "next-intl/server";
import { TextLink } from "@/components/ui/link";
import { getCategories, getProducts } from "./data";
import { ProductGrid } from "./product-grid";
import { STORE_ROUTES } from "./routes";

// docs/plan/04-catalog-and-content.md: up to eight products in a block.
const HOME_PRODUCTS = 8;

/** Categories and newest products of the home. An empty block is not shown. */
export async function HomeProducts() {
  const [categories, page] = await Promise.all([getCategories(), getProducts({})]);
  if (!page?.items.length) return null;
  const t = await getTranslations("store");

  return (
    <>
      <nav aria-label={t("categories")} className="flex flex-wrap gap-4">
        {categories?.map((category) => (
          <TextLink
            key={category.slug}
            href={STORE_ROUTES.category(category.slug)}
            prefetch={false}
            className="flex min-h-control items-center"
          >
            {category.name}
          </TextLink>
        ))}
      </nav>
      <section aria-labelledby="newest" className="flex flex-col gap-4">
        <h2 id="newest" className="text-xl font-semibold">
          {t("newest")}
        </h2>
        <ProductGrid products={page.items.slice(0, HOME_PRODUCTS)} />
        <TextLink href={STORE_ROUTES.products} prefetch={false}>
          {t("seeAll")}
        </TextLink>
      </section>
    </>
  );
}
