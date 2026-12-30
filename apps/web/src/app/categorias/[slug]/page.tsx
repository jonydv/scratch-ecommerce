import type { Metadata } from "next";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { getCategories } from "@/features/store/data";
import { parseFilters } from "@/features/store/filters";
import { Listing } from "@/features/store/listing";
import { STORE_ROUTES } from "@/features/store/routes";
import { notFound } from "next/navigation";

type Props = PageProps<"/categorias/[slug]">;

async function findCategory(params: Props["params"]) {
  const { slug } = await params;
  return (await getCategories())?.find((category) => category.slug === slug);
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await findCategory(params))?.name };
}

async function Category({ params, searchParams }: Props) {
  const category = await findCategory(params);
  if (!category) notFound();
  const query = await searchParams;
  const { before } = query;

  return (
    <>
      <h1 className="text-3xl font-extrabold">{category.name}</h1>
      <Listing
        path={STORE_ROUTES.category(category.slug)}
        category={category.slug}
        before={typeof before === "string" ? before : undefined}
        filters={parseFilters(query)}
      />
    </>
  );
}

export default function CategoryPage(props: Props) {
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-8">
      <Suspense fallback={<Spinner />}>
        <Category {...props} />
      </Suspense>
    </main>
  );
}
