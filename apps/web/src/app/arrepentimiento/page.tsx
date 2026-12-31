import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { RequestForm } from "@/features/returns/request-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("returns"))("title") };
}

export default function WithdrawalPage() {
  const t = useTranslations("returns");

  return (
    <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-extrabold">{t("title")}</h1>
      <p>{t("intro")}</p>
      <RequestForm />
    </main>
  );
}
