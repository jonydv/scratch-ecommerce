import NextLink from "next/link";
import { getTranslations } from "next-intl/server";
import { TextLink } from "@/components/ui/link";
import { getCategories, getProducts } from "./data";
import { ProductGrid } from "./product-grid";
import { STORE_ROUTES } from "./routes";

// docs/plan/04-catalog-and-content.md: up to eight products in a block.
const HOME_PRODUCTS = 8;

/** Categories and newest products of the home. An empty block is not shown. */
export async function HomeProducts() {
  const [categories, page, featured, onSale] = await Promise.all([
    getCategories(),
    getProducts({}),
    getProducts({ featured: true }),
    getProducts({ on_sale: true }),
  ]);
  if (!page?.items.length) return null;
  const t = await getTranslations("store");

  return (
    <>
      <nav aria-label={t("categories")} className="flex gap-4 overflow-x-auto py-1">
        {categories?.map((category) => (
          <NextLink
            key={category.slug}
            href={STORE_ROUTES.category(category.slug)}
            prefetch={false}
            className="group flex w-tile shrink-0 flex-col items-center gap-2 rounded-md text-center text-sm font-medium"
          >
            {category.image_key ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={`/media/${category.image_key}`}
                alt=""
                width={96}
                height={96}
                loading="lazy"
                className="size-tile rounded-full border border-divider bg-card object-cover"
              />
            ) : (
              // Without a photo, the initial stands for the category.
              <span
                aria-hidden
                className="flex size-tile items-center justify-center rounded-full border border-divider bg-card font-display text-3xl font-bold group-hover:bg-accent group-hover:text-on-accent"
              >
                {category.name.charAt(0)}
              </span>
            )}
            {category.name}
          </NextLink>
        ))}
      </nav>
      {/* An empty block is not shown. */}
      {[
        { id: "sale", title: t("onSale"), items: onSale?.items },
        { id: "featured", title: t("featured"), items: featured?.items },
      ].map(
        ({ id, title, items }) =>
          items &&
          items.length > 0 && (
            <section key={id} aria-labelledby={id} className="flex flex-col gap-4">
              <h2 id={id} className="text-2xl font-bold">
                {title}
              </h2>
              <ProductGrid products={items.slice(0, HOME_PRODUCTS)} swipe />
            </section>
          ),
      )}
      <section aria-labelledby="newest" className="flex flex-col gap-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h2 id="newest" className="text-2xl font-bold">
            {t("newest")}
          </h2>
          <TextLink href={STORE_ROUTES.products} prefetch={false} className="font-semibold">
            {t("seeAll")}
          </TextLink>
        </div>
        <ProductGrid products={page.items.slice(0, HOME_PRODUCTS)} swipe />
      </section>
    </>
  );
}
