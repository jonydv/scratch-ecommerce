import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Button } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { staffLogoutAction } from "@/features/staff/actions";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("staff.home"))("title") };
}

async function Home() {
  const { staff } = await requireStaff();
  const t = await getTranslations("staff");
  const sections = [
    {
      permission: "edit_catalog",
      href: STAFF_ROUTES.promotions,
      label: (await getTranslations("promotions"))("title"),
    },
    {
      permission: "edit_content",
      href: STAFF_ROUTES.contents,
      label: (await getTranslations("content"))("title"),
    },
    {
      permission: "manage_shipping",
      href: STAFF_ROUTES.localities,
      label: (await getTranslations("localities"))("title"),
    },
    {
      permission: "manage_waiting_list",
      href: STAFF_ROUTES.waitingList,
      label: (await getTranslations("waitingList"))("title"),
    },
    {
      permission: "access_backoffice",
      href: STAFF_ROUTES.products,
      label: (await getTranslations("catalog.products"))("title"),
    },
    {
      permission: "edit_catalog",
      href: STAFF_ROUTES.categories,
      label: (await getTranslations("catalog.categories"))("title"),
    },
    { permission: "manage_users", href: STAFF_ROUTES.users, label: t("users.title") },
    { permission: "view_audit", href: STAFF_ROUTES.audit, label: t("audit.title") },
  ] as const;

  return (
    <>
      <p>{t("home.signedInAs", { name: staff.full_name })}</p>
      <ul className="flex flex-col">
        {sections
          .filter((section) => staff.permissions.includes(section.permission))
          .map((section) => (
            <li key={section.href}>
              <TextLink
                href={section.href}
                prefetch={false}
                className="flex min-h-control items-center"
              >
                {section.label}
              </TextLink>
            </li>
          ))}
      </ul>
      <form action={staffLogoutAction}>
        <Button type="submit" variant="ghost">
          {t("home.logout")}
        </Button>
      </form>
    </>
  );
}

export default function BackofficePage() {
  const t = useTranslations("staff.home");

  return (
    <Panel title={t("title")}>
      <Home />
    </Panel>
  );
}
