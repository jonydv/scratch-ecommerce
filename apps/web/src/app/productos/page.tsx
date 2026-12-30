import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { Listing } from "@/features/store/listing";
import { STORE_ROUTES } from "@/features/store/routes";
import { SearchForm } from "@/features/store/search-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("store"))("products") };
}

type Props = PageProps<"/productos">;

const one = (value: string | string[] | undefined) =>
  typeof value === "string" ? value : undefined;

async function Results({ searchParams }: Pick<Props, "searchParams">) {
  const { q, before } = await searchParams;

  return (
    <>
      <SearchForm text={one(q)} />
      <Listing path={STORE_ROUTES.products} q={one(q)} before={one(before)} />
    </>
  );
}

export default function ProductsPage({ searchParams }: Props) {
  const t = useTranslations("store");

  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8">
      <h1 className="text-2xl font-semibold">{t("products")}</h1>
      <Suspense fallback={<Spinner />}>
        <Results searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
