import type { Metadata } from "next";
import Image from "next/image";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { CategoryImageForms, MoveCategoryForm } from "@/features/catalog/category-forms";
import { CategoryForm } from "@/features/catalog/product-forms";
import { SortableCategories } from "@/features/catalog/sortable-categories";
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
  const canEdit = staff.permissions.includes("edit_catalog");

  const row = (category: (typeof data)[number], index: number) => (
    <>
      <div className="flex items-center gap-3">
        {category.image_key && (
          <Image
            src={`/media/${category.image_key}`}
            alt=""
            width={96}
            height={96}
            unoptimized
            className="size-12 rounded-full object-cover"
          />
        )}
        <p className="font-semibold">{category.name}</p>
      </div>
      {category.requires_size_guide && (
        <p className="text-sm text-text-muted">{t("requiresSizeGuide")}</p>
      )}
      {canEdit && (
        <>
          {index > 0 && <MoveCategoryForm id={category.id} name={category.name} />}
          <details className="w-full">
            <summary className="min-h-control cursor-pointer">
              {t("changeImage", { name: category.name })}
            </summary>
            <div className="pt-3">
              <CategoryImageForms
                id={category.id}
                name={category.name}
                hasImage={Boolean(category.image_key)}
              />
            </div>
          </details>
        </>
      )}
    </>
  );

  return (
    <>
      {data.length === 0 && <p>{t("empty")}</p>}
      {canEdit ? (
        <SortableCategories
          items={data.map((category, index) => ({
            id: category.id,
            content: row(category, index),
          }))}
        />
      ) : (
        <ul className="flex flex-col divide-y divide-divider">
          {data.map((category, index) => (
            <li key={category.id} className="flex flex-col items-start gap-2 py-3">
              {row(category, index)}
            </li>
          ))}
        </ul>
      )}
      {canEdit && <CategoryForm count={data.length} />}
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
