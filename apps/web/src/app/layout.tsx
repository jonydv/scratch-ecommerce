import type { Metadata } from "next";
import { NextIntlClientProvider } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Footer, NoticeBar } from "@/features/content/site";
import { Header } from "@/features/store/header";
import { TabBar } from "@/features/store/tab-bar";
import { THEME_SCRIPT } from "@/features/theme/script";
import { LOCALE } from "@/i18n/config";
import { fontClassNames } from "@/styles/font";
import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("app");
  return {
    title: { default: t("name"), template: `%s | ${t("name")}` },
    description: t("description"),
  };
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // The theme script changes the element before React reads it.
    <html lang={LOCALE} className={fontClassNames.join(" ")} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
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
          <TabBar />
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
