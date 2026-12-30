import NextLink from "next/link";
import { Search, ShoppingBag, User } from "lucide-react";
import { useTranslations } from "next-intl";
import { ROUTES } from "@/features/auth/routes";
import { ThemeToggle } from "@/features/theme/toggle";
import { STORE_ROUTES } from "./routes";

const ICON_LINK =
  "hidden size-control shrink-0 items-center justify-center rounded-full border border-divider bg-card md:flex";

/** Does not read the session, so pages stay prerendered and cacheable. */
export function Header() {
  const t = useTranslations();

  return (
    <header
      data-chrome="store"
      className="top-0 z-10 border-b border-divider bg-background/90 backdrop-blur-md md:sticky"
    >
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
        <NextLink
          href={STORE_ROUTES.home}
          className="mr-auto flex min-h-control items-center rounded-sm font-display text-xl font-extrabold tracking-tight md:mr-0"
        >
          {t("app.name")}
        </NextLink>
        {/* Prefetching would load these pages on every visit, past the size budget. */}
        <nav aria-label={t("store.navLabel")} className="mr-auto hidden md:flex">
          <NextLink
            href={STORE_ROUTES.products}
            prefetch={false}
            className="flex min-h-control items-center rounded-full px-4 font-medium hover:bg-surface"
          >
            {t("store.products")}
          </NextLink>
        </nav>
        {/* A plain form, so searching works without JavaScript. */}
        <form
          action={STORE_ROUTES.products}
          role="search"
          className="order-last flex w-full items-center gap-2 md:order-none md:w-auto"
        >
          <div className="relative flex-1">
            <Search
              aria-hidden
              className="pointer-events-none absolute top-3 left-4 hidden size-indicator text-text-muted sm:block"
            />
            <input
              type="search"
              name="q"
              aria-label={t("store.search")}
              placeholder={t("store.searchPlaceholder")}
              className="min-h-control w-full rounded-full border border-control-border bg-card px-4 text-base sm:pl-12"
            />
          </div>
          <button
            type="submit"
            aria-label={t("store.searchSubmit")}
            className="flex min-h-control min-w-control cursor-pointer items-center justify-center rounded-full bg-primary font-semibold text-on-primary hover:bg-primary-hover sm:px-4"
          >
            <Search aria-hidden className="size-indicator sm:hidden" />
            <span className="hidden sm:inline">{t("store.searchSubmit")}</span>
          </button>
        </form>
        <ThemeToggle />
        <NextLink
          href={ROUTES.account}
          prefetch={false}
          aria-label={t("auth.account.title")}
          className={ICON_LINK}
        >
          <User aria-hidden className="size-indicator" />
        </NextLink>
        <NextLink
          href={STORE_ROUTES.cart}
          prefetch={false}
          aria-label={t("cart.short")}
          className={ICON_LINK}
        >
          <ShoppingBag aria-hidden className="size-indicator" />
        </NextLink>
      </div>
    </header>
  );
}
