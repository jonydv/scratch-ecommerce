import NextLink from "next/link";
import { useTranslations } from "next-intl";
import { Price } from "@/components/ui/price";
import type { ProductSummary } from "./data";
import { Photo } from "./photo";
import { STORE_ROUTES } from "./routes";

export function ProductGrid({ products }: { products: ProductSummary[] }) {
  const t = useTranslations("store");

  return (
    <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
      {products.map((product) => (
        <li key={product.id}>
          {/* The whole card is the link. Prefetching every product would cost data. */}
          <NextLink
            href={STORE_ROUTES.product(product.slug)}
            prefetch={false}
            className="flex h-full flex-col overflow-hidden rounded-lg border border-divider hover:shadow-card"
          >
            <Photo imageKey={product.image_key} alt="" />
            <span className="flex flex-col gap-1 p-3">
              <span className="font-medium">{product.name}</span>
              <span className="text-lg font-semibold">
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
