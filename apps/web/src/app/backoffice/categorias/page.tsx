import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { CategoryForm } from "@/features/catalog/product-forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("catalog.categories"))("title") };
}

async function Categories() {
  const { staff, client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/categories");
  const t = await getTranslations("catalog.categories");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  return (
    <>
      {data.length === 0 && <p>{t("empty")}</p>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.map((category) => (
          <li key={category.id} className="py-3">
            <p className="font-semibold">{category.name}</p>
            {category.requires_size_guide && (
              <p className="text-sm text-text-muted">{t("requiresSizeGuide")}</p>
            )}
          </li>
        ))}
      </ul>
      {staff.permissions.includes("edit_catalog") && <CategoryForm count={data.length} />}
    </>
  );
}

export default function CategoriesPage() {
  const t = useTranslations("catalog.categories");

  return (
    <Panel title={t("title")}>
      <Categories />
    </Panel>
  );
}
