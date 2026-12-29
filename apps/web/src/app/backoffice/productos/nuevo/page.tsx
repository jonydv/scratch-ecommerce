import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { NewProductForm } from "@/features/catalog/product-forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("catalog.product"))("newTitle") };
}

async function NewProduct() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/categories");

  return <NewProductForm categories={data ?? []} />;
}

export default function NewProductPage() {
  const t = useTranslations("catalog.product");

  return (
    <Panel title={t("newTitle")}>
      <NewProduct />
    </Panel>
  );
}
