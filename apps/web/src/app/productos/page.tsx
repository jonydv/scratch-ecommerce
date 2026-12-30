import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { parseFilters } from "@/features/store/filters";
import { Listing } from "@/features/store/listing";
import { STORE_ROUTES } from "@/features/store/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("store"))("products") };
}

type Props = PageProps<"/productos">;

const one = (value: string | string[] | undefined) =>
  typeof value === "string" ? value : undefined;

async function Results({ searchParams }: Pick<Props, "searchParams">) {
  const params = await searchParams;

  return (
    <Listing
      path={STORE_ROUTES.products}
      q={one(params.q)}
      before={one(params.before)}
      filters={parseFilters(params)}
    />
  );
}

export default function ProductsPage({ searchParams }: Props) {
  const t = useTranslations("store");

  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-extrabold">{t("products")}</h1>
      <Suspense fallback={<Spinner />}>
        <Results searchParams={searchParams} />
      </Suspense>
    </main>
  );
}
