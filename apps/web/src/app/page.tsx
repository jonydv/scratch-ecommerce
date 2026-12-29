import { useTranslations } from "next-intl";

export default function Home() {
  const t = useTranslations();

  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-3 px-4 py-12">
      <h1 className="text-3xl font-semibold">{t("app.name")}</h1>
      <p className="text-text-muted">{t("home.comingSoon")}</p>
    </main>
  );
}
