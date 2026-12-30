import { House, LayoutGrid, ShoppingBag, User } from "lucide-react";
import { useTranslations } from "next-intl";
import { Suspense } from "react";
import { ROUTES } from "@/features/auth/routes";
import { STORE_ROUTES } from "./routes";
import { TabLink } from "./tab-link";

/** The navigation of phones, within reach of the thumb. */
export function TabBar() {
  const t = useTranslations();
  const tabs = [
    { href: STORE_ROUTES.home, label: t("store.home"), Icon: House },
    { href: STORE_ROUTES.products, label: t("store.products"), Icon: LayoutGrid },
    { href: STORE_ROUTES.cart, label: t("cart.short"), Icon: ShoppingBag },
    { href: ROUTES.account, label: t("auth.account.title"), Icon: User },
  ];

  return (
    <nav
      data-chrome="store"
      aria-label={t("store.tabsLabel")}
      className="fixed inset-x-0 bottom-0 z-10 grid h-tabbar grid-cols-4 border-t border-divider bg-card md:hidden"
    >
      {tabs.map(({ href, label, Icon }) => {
        const content = (
          <>
            <span className="flex w-12 justify-center rounded-full py-1 group-aria-[current=page]:bg-accent group-aria-[current=page]:text-on-accent">
              <Icon aria-hidden className="size-indicator" />
            </span>
            {label}
          </>
        );
        return (
          // Which page is current is only known with the request.
          <Suspense key={href} fallback={<span />}>
            <TabLink href={href}>{content}</TabLink>
          </Suspense>
        );
      })}
    </nav>
  );
}
