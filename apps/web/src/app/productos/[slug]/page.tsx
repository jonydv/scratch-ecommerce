import type { Metadata } from "next";
import NextLink from "next/link";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { buttonVariants } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { Price } from "@/components/ui/price";
import { RichText } from "@/components/ui/rich-text";
import { Spinner } from "@/components/ui/spinner";
import { addToCartAction } from "@/features/cart/actions";
import { getProduct } from "@/features/store/data";
import { DeliveryBox } from "@/features/store/delivery-box";
import { productJsonLd } from "@/features/store/json-ld";
import { Photo } from "@/features/store/photo";
import { STORE_ROUTES } from "@/features/store/routes";
import { selectedVariant, variantFor, variantName } from "@/features/store/variants";
import { cn } from "@/lib/utils";

type Props = PageProps<"/productos/[slug]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const product = await getProduct((await params).slug);
  return { title: product?.name, description: product?.description_text.slice(0, 160) };
}

const CHIP =
  "flex min-h-control min-w-control items-center justify-center rounded-md border bg-card px-4 font-semibold";

async function Product({ params, searchParams }: Props) {
  const product = await getProduct((await params).slug);
  if (!product) notFound();
  const { v, cambio } = await searchParams;
  const current = selectedVariant(product.variants, typeof v === "string" ? v : undefined);
  if (!current) notFound();
  const t = await getTranslations("store");

  const colors = Object.values(current.option_values);
  const photos = product.images.filter((image) => !image.color || colors.includes(image.color));
  const address = STORE_ROUTES.product(product.slug);

  return (
    <>
      <script
        type="application/ld+json"
        // Built from our own data and escaped, so it cannot close the element.
        dangerouslySetInnerHTML={{ __html: productJsonLd(product) }}
      />
      {product.category && (
        <TextLink href={STORE_ROUTES.category(product.category.slug)} prefetch={false}>
          {product.category.name}
        </TextLink>
      )}
      <div className="grid items-start gap-6 md:grid-cols-2 lg:gap-12">
        <ul className="flex flex-col gap-4">
          {(photos.length ? photos : [null]).map((photo, index) => (
            <li key={photo?.key ?? "none"}>
              <Photo
                imageKey={photo?.key ?? null}
                alt={t("photoAlt", { name: product.name, number: index + 1 })}
                eager={index === 0}
                className="rounded-lg border border-divider bg-card"
              />
            </li>
          ))}
        </ul>

        <div className="flex flex-col gap-4 md:sticky md:top-header">
          <h1 className="text-4xl font-extrabold">{product.name}</h1>
          {product.brand && <p className="text-text-muted">{product.brand}</p>}
          <p className="font-display text-3xl font-bold">
            <Price cents={current.price_cents} originalCents={current.original_price_cents} />
          </p>

          {product.options.map((option) => (
            <div key={option.name} className="flex flex-col gap-2">
              <h2 className="font-semibold">{option.name}</h2>
              <ul className="flex flex-wrap gap-2">
                {option.values.map((value) => {
                  const target = variantFor(product.variants, current, option.name, value);
                  const chosen = current.option_values[option.name] === value;
                  return (
                    <li key={value}>
                      {target ? (
                        <NextLink
                          href={`${address}?v=${target.id}`}
                          prefetch={false}
                          scroll={false}
                          aria-current={chosen ? "true" : undefined}
                          className={cn(
                            CHIP,
                            chosen
                              ? "border-primary bg-accent text-on-accent ring-2 ring-primary"
                              : "border-control-border",
                          )}
                        >
                          {value}
                        </NextLink>
                      ) : (
                        <span className={cn(CHIP, "border-dashed border-control-border")}>
                          <s className="text-text-muted">{value}</s>
                          <span className="sr-only">{t("outOfStock")}</span>
                        </span>
                      )}
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}

          {current.available ? (
            <form action={addToCartAction}>
              <input type="hidden" name="variantId" value={current.id} />
              <button type="submit" className={cn(buttonVariants(), "w-full")}>
                {t("addToCart")}
                <span className="sr-only"> {variantName(current.option_values)}</span>
              </button>
            </form>
          ) : (
            <p className="font-semibold">{t("outOfStock")}</p>
          )}

          <DeliveryBox slug={product.slug} variantId={current.id} changed={cambio === "1"} />

          <RichText html={product.description} />
          {product.size_guide && (
            <details className="rounded-lg border border-divider bg-card p-4">
              <summary className="cursor-pointer font-semibold">{t("sizeGuide")}</summary>
              <RichText html={product.size_guide} className="pt-3" />
            </details>
          )}
        </div>
      </div>
    </>
  );
}

export default function ProductPage(props: Props) {
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-6">
      <Suspense fallback={<Spinner />}>
        <Product {...props} />
      </Suspense>
    </main>
  );
}
