import { useTranslations } from "next-intl";

export default function Home() {
  const t = useTranslations();

  return (
    <main>
      <h1>{t("app.name")}</h1>
      <p>{t("home.comingSoon")}</p>
    </main>
  );
}
