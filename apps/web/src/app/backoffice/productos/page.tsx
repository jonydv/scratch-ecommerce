import type { Metadata } from "next";
import Image from "next/image";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Pagination } from "@/components/ui/pagination";
import { PhotoPlaceholder } from "@/features/catalog/photo-placeholder";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("catalog.products"))("title") };
}

type Props = PageProps<"/backoffice/productos">;

async function Products({ searchParams }: Pick<Props, "searchParams">) {
  const { staff, client } = await requireStaff();
  const { before } = await searchParams;
  const cursor = typeof before === "string" ? before : undefined;
  const { data } = await client.GET("/api/v1/staff/products", {
    params: { query: { before: cursor } },
  });
  const t = await getTranslations("catalog");
  if (!data) return <Alert variant="danger" title={t("products.unavailable")} />;

  return (
    <>
      {staff.permissions.includes("edit_catalog") && (
        <TextLink href={STAFF_ROUTES.newProduct} prefetch={false}>
          {t("products.new")}
        </TextLink>
      )}
      {cursor && <TextLink href={STAFF_ROUTES.products}>{t("products.newest")}</TextLink>}
      {data.items.length === 0 && <p>{t("products.empty")}</p>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.items.map((product) => (
          <li key={product.id} className="flex items-center gap-4 py-3">
            {product.image_key ? (
              // Decorative: the name of the product is right beside it.
              <Image
                src={`/media/${product.image_key}`}
                alt=""
                width={64}
                height={64}
                unoptimized
                className="size-16 shrink-0 rounded-md border border-divider object-contain"
              />
            ) : (
              <PhotoPlaceholder className="size-16 shrink-0" />
            )}
            <div className="flex flex-col gap-1">
              <TextLink href={STAFF_ROUTES.product(product.id)} prefetch={false}>
                {product.name}
              </TextLink>
              <p className="text-sm text-text-muted">
                {t(`status.${product.status}`)} ·{" "}
                {t("products.variants", { count: product.variant_count })}
              </p>
            </div>
          </li>
        ))}
      </ul>
      <Pagination
        nextHref={
          data.next_cursor ? `${STAFF_ROUTES.products}?before=${data.next_cursor}` : undefined
        }
      />
    </>
  );
}

export default function ProductsPage({ searchParams }: Props) {
  const t = useTranslations("catalog.products");

  return (
    <Panel title={t("title")}>
      <Products searchParams={searchParams} />
    </Panel>
  );
}
