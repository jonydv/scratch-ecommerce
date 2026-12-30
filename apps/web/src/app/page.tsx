import { CalendarCheck, Truck } from "lucide-react";
import { useTranslations } from "next-intl";
import { Suspense } from "react";
import { buttonVariants } from "@/components/ui/button";
import { Banners } from "@/features/store/banners";
import { HomeProducts } from "@/features/store/home-products";
import { HowToBuy } from "@/features/store/how-to-buy";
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
    <main className="mx-auto flex max-w-6xl flex-col gap-12 px-4 py-4">
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="relative flex flex-col items-start justify-end gap-4 overflow-hidden rounded-lg bg-hero p-6 text-on-hero sm:p-12 lg:col-span-2">
          <h1 className="text-4xl font-extrabold sm:text-6xl">{t("home.headline")}</h1>
          <p className="max-w-md text-lg">{t("home.comingSoon")}</p>
          <a href="#waiting-list" className={buttonVariants()}>
            {t("home.waitingList.title")}
          </a>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
          <div className="flex flex-col justify-end gap-2 rounded-lg bg-primary p-6 text-on-primary">
            <Truck aria-hidden className="size-8" />
            <h2 className="text-xl font-bold">{t("home.delivery.title")}</h2>
            <p>{t("home.delivery.text")}</p>
          </div>
          <div className="flex flex-col justify-end gap-2 rounded-lg border border-divider bg-card p-6">
            <CalendarCheck aria-hidden className="size-8" />
            <h2 className="text-xl font-bold">{t("home.day.title")}</h2>
            <p className="text-text-muted">{t("home.day.text")}</p>
          </div>
        </div>
      </div>
      <Suspense>
        <Banners />
      </Suspense>
      <Suspense>
        <HomeProducts />
      </Suspense>
      <Suspense>
        <HowToBuy />
      </Suspense>
      <section
        aria-labelledby="waiting-list"
        className="flex w-full max-w-xl flex-col gap-4 self-center rounded-lg border border-divider bg-card p-6"
      >
        <h2 id="waiting-list" className="text-2xl font-bold">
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
