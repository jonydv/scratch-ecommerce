import type { Metadata } from "next";
import { NextIntlClientProvider, useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { TextLink } from "@/components/ui/link";
import { ROUTES } from "@/features/auth/routes";
import { Footer, NoticeBar } from "@/features/content/site";
import { STORE_ROUTES } from "@/features/store/routes";
import { LOCALE } from "@/i18n/config";
import { font } from "@/styles/font";
import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("app");
  return {
    title: { default: t("name"), template: `%s | ${t("name")}` },
    description: t("description"),
  };
}

/** Does not read the session, so pages stay prerendered and cacheable. */
function Header() {
  const t = useTranslations();

  return (
    <header className="flex flex-wrap items-center justify-between gap-x-4 border-b border-divider px-4">
      <TextLink href="/" className="flex min-h-control items-center font-semibold">
        {t("app.name")}
      </TextLink>
      {/* Prefetching would load these pages on every visit, past the size budget. */}
      <nav aria-label={t("store.navLabel")} className="flex gap-4">
        <TextLink
          href={STORE_ROUTES.products}
          prefetch={false}
          className="flex min-h-control items-center"
        >
          {t("store.products")}
        </TextLink>
        <TextLink
          href={STORE_ROUTES.cart}
          prefetch={false}
          className="flex min-h-control items-center"
        >
          {t("cart.short")}
        </TextLink>
        <TextLink
          href={ROUTES.account}
          prefetch={false}
          className="flex min-h-control items-center"
        >
          {t("auth.account.title")}
        </TextLink>
      </nav>
    </header>
  );
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang={LOCALE} className={font.variable}>
      <body>
        <NextIntlClientProvider>
          <Suspense>
            <NoticeBar />
          </Suspense>
          <Header />
          {children}
          <Suspense>
            <Footer />
          </Suspense>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
