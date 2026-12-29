import { useTranslations } from "next-intl";
import { TextLink } from "@/components/ui/link";

export default function NotFound() {
  const t = useTranslations("notFound");

  return (
    <main className="mx-auto flex max-w-2xl flex-col items-start gap-3 px-4 py-12">
      <h1 className="text-2xl font-semibold">{t("title")}</h1>
      <TextLink href="/">{t("backHome")}</TextLink>
    </main>
  );
}
