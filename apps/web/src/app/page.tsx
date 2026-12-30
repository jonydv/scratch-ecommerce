import { useTranslations } from "next-intl";
import { Suspense } from "react";
import { HomeProducts } from "@/features/store/home-products";
import { RESULT_PARAM } from "@/features/waiting-list/results";
import { WaitingListForm } from "@/features/waiting-list/waiting-list-form";

type Props = PageProps<"/">;

async function Signup({ searchParams }: Pick<Props, "searchParams">) {
  const result = (await searchParams)[RESULT_PARAM];
  return <WaitingListForm result={typeof result === "string" ? result : undefined} />;
}

export default function Home({ searchParams }: Props) {
  const t = useTranslations();

  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-8 px-4 py-12">
      <div className="flex flex-col gap-3">
        <h1 className="text-3xl font-semibold">{t("app.name")}</h1>
        <p className="text-text-muted">{t("home.comingSoon")}</p>
      </div>
      <Suspense>
        <HomeProducts />
      </Suspense>
      <section aria-labelledby="waiting-list" className="flex max-w-md flex-col gap-4">
        <h2 id="waiting-list" className="text-xl font-semibold">
          {t("home.waitingList.title")}
        </h2>
        {/* The form is in the static page; only the answer to it depends on the request. */}
        <Suspense fallback={<WaitingListForm />}>
          <Signup searchParams={searchParams} />
        </Suspense>
      </section>
    </main>
  );
}
