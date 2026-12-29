import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Photos } from "@/features/catalog/photos";
import { ProductForm, StatusForms } from "@/features/catalog/product-forms";
import { StockForm, VariantForm } from "@/features/catalog/variant-forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("catalog.product"))("title") };
}

type Props = PageProps<"/backoffice/productos/[productId]">;

async function Product({ params }: Pick<Props, "params">) {
  const { staff, client } = await requireStaff();
  const { productId } = await params;
  const [{ data: product }, { data: categories }] = await Promise.all([
    client.GET("/api/v1/staff/products/{product_id}", {
      params: { path: { product_id: productId } },
    }),
    client.GET("/api/v1/staff/categories"),
  ]);
  const t = await getTranslations("catalog");
  if (!product) return <Alert variant="danger" title={t("product.unavailable")} />;

  const canEdit = staff.permissions.includes("edit_catalog");
  const canAdjust = staff.permissions.includes("adjust_stock");

  return (
    <>
      <TextLink href={STAFF_ROUTES.products} prefetch={false}>
        {t("product.back")}
      </TextLink>

      <section aria-labelledby="status" className="flex flex-col gap-4">
        <h2 id="status" className="text-xl font-semibold">
          {product.name}
        </h2>
        <p>{t("product.status", { status: t(`status.${product.status}`) })}</p>
        {product.missing.length > 0 && (
          <Alert variant="warning" title={t("product.missingTitle")}>
            <ul>
              {product.missing.map((item) => (
                <li key={item}>{t(`missing.${item}`)}</li>
              ))}
            </ul>
          </Alert>
        )}
        {canEdit && <StatusForms product={product} />}
      </section>

      {canEdit && (
        <section aria-labelledby="data" className="flex flex-col gap-4">
          <h2 id="data" className="text-xl font-semibold">
            {t("product.data")}
          </h2>
          <ProductForm product={product} categories={categories ?? []} />
        </section>
      )}

      <section aria-labelledby="variants" className="flex flex-col gap-2">
        <h2 id="variants" className="text-xl font-semibold">
          {t("product.variants")}
        </h2>
        {product.variants.map((variant) => {
          const name = Object.values(variant.option_values).join(" / ") || t("variant.only");
          return (
            <details
              key={variant.id}
              open={product.variants.length === 1}
              className="rounded-md border border-divider p-4"
            >
              <summary className="min-h-control cursor-pointer font-semibold">
                {t("variant.summary", { name, stock: variant.stock ?? t("variant.noStock") })}
              </summary>
              <div className="flex flex-col gap-6 pt-4">
                {canEdit && <VariantForm productId={product.id} variant={variant} />}
                {canAdjust && <StockForm productId={product.id} variant={variant} />}
              </div>
            </details>
          );
        })}
      </section>

      {canEdit && (
        <section aria-labelledby="photos" className="flex flex-col gap-4">
          <h2 id="photos" className="text-xl font-semibold">
            {t("photos.title")}
          </h2>
          <Photos product={product} />
        </section>
      )}
    </>
  );
}

export default function ProductPage({ params }: Props) {
  const t = useTranslations("catalog.product");

  return (
    <Panel title={t("title")}>
      <Product params={params} />
    </Panel>
  );
}
