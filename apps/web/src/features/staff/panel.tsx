import type { ReactNode } from "react";
import { useTranslations } from "next-intl";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { TextLink } from "@/components/ui/link";
import { STAFF_ROUTES } from "./routes";

/** Frame of the backoffice pages. What depends on the session loads inside it. */
export function Panel({ title, children }: { title: string; children: ReactNode }) {
  const t = useTranslations("staff");

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-8">
      <nav aria-label={t("navLabel")} className="flex flex-wrap gap-4">
        <TextLink href={STAFF_ROUTES.home} prefetch={false}>
          {t("home.title")}
        </TextLink>
      </nav>
      <h1 className="text-2xl font-semibold">{title}</h1>
      <Suspense fallback={<Spinner />}>{children}</Suspense>
    </main>
  );
}
