import NextLink from "next/link";
import { useTranslations } from "next-intl";
import { Price } from "@/components/ui/price";
import type { ProductSummary } from "./data";
import { Photo } from "./photo";
import { STORE_ROUTES } from "./routes";

const discount = (cents: number, original: number) => Math.round(100 - (cents * 100) / original);

export function ProductGrid({ products }: { products: ProductSummary[] }) {
  const t = useTranslations("store");

  return (
    <ul className="grid grid-cols-2 gap-x-3 gap-y-6 sm:grid-cols-3 sm:gap-x-4 lg:grid-cols-4">
      {products.map((product) => (
        <li key={product.id}>
          {/* The whole card is the link. Prefetching every product would cost data. */}
          <NextLink
            href={STORE_ROUTES.product(product.slug)}
            prefetch={false}
            className="group flex h-full flex-col gap-2 rounded-lg"
          >
            <span className="relative block overflow-hidden rounded-lg border border-divider bg-card group-hover:shadow-card">
              <Photo
                imageKey={product.image_key}
                alt=""
                className="transition-transform duration-250 group-hover:scale-105"
              />
              {product.original_price_cents && (
                // Decoration: the two prices below already say it.
                <span
                  aria-hidden
                  className="absolute top-3 left-3 rounded-full bg-card px-3 py-1 text-sm font-bold text-sale"
                >
                  -{discount(product.price_cents, product.original_price_cents)} %
                </span>
              )}
            </span>
            <span className="flex flex-col gap-1 px-1">
              <span className="font-medium">{product.name}</span>
              <span className="font-display text-lg font-bold">
                {product.price_varies && <span className="text-sm font-normal">{t("from")} </span>}
                <Price cents={product.price_cents} originalCents={product.original_price_cents} />
              </span>
              {!product.available && (
                <span className="text-sm text-text-muted">{t("outOfStock")}</span>
              )}
            </span>
          </NextLink>
        </li>
      ))}
    </ul>
  );
}
