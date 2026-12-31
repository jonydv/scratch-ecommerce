import NextLink from "next/link";
import { connection } from "next/server";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { cache, Suspense } from "react";
import { buttonVariants } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { STORE_ROUTES } from "@/features/store/routes";
import { api } from "@/lib/api/client";

/** Read once per request, for the notice and the footer. */
const getSite = cache(async () => {
  await connection();
  try {
    return (await api().GET("/api/v1/store/site")).data;
  } catch {
    return undefined;
  }
});

export async function NoticeBar() {
  const site = await getSite();
  if (!site?.notice) return null;
  const className = "block bg-primary px-4 py-2 text-center text-sm text-on-primary";

  return site.notice_link ? (
    <NextLink href={site.notice_link} prefetch={false} className={`${className} underline`}>
      {site.notice}
    </NextLink>
  ) : (
    <p className={className}>{site.notice}</p>
  );
}

async function PageLinks() {
  const site = await getSite();
  if (!site?.pages.length) return null;
  const t = await getTranslations("content");

  return (
    <nav aria-label={t("footerLabel")} className="flex flex-wrap justify-center gap-x-6">
      {site.pages.map((page) => (
        <TextLink
          key={page.slug}
          href={`/info/${page.slug}`}
          prefetch={false}
          className="flex min-h-control items-center text-sm"
        >
          {page.title}
        </TextLink>
      ))}
    </nav>
  );
}

/** The botón de arrepentimiento is required by law: it never waits nor hides. */
export function Footer() {
  const t = useTranslations("returns");

  return (
    <footer
      data-chrome="store"
      className="flex flex-col items-center gap-3 border-t border-divider px-4 py-6"
    >
      <NextLink
        href={STORE_ROUTES.withdrawal}
        prefetch={false}
        className={buttonVariants({ variant: "secondary" })}
      >
        {t("button")}
      </NextLink>
      <Suspense>
        <PageLinks />
      </Suspense>
    </footer>
  );
}
