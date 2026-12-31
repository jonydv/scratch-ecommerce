import {
  Boxes,
  ClipboardList,
  House,
  Images,
  type LucideIcon,
  Mail,
  MapPin,
  Megaphone,
  Package,
  Tag,
  Tags,
  Truck,
  Undo2,
  Users,
} from "lucide-react";
import NextLink from "next/link";
import { getTranslations } from "next-intl/server";
import { requireStaff } from "./current";
import { STAFF_ROUTES } from "./routes";

const LINK =
  "flex min-h-control shrink-0 items-center gap-3 rounded-md px-3 font-medium hover:bg-surface";

/** Only the sections that the person may open. The API checks each call again. */
export async function StaffNav() {
  const { staff } = await requireStaff();
  const t = await getTranslations();
  // Any of the permissions of a section, separated by spaces, is enough to open it.
  const sections: [string, string, string, LucideIcon][] = [
    ["view_orders prepare_orders", STAFF_ROUTES.orders, t("orders.staff.title"), Package],
    ["deliver_orders", STAFF_ROUTES.route, t("orders.fulfilment.title"), Truck],
    ["view_orders prepare_orders", STAFF_ROUTES.returns, t("returns.staff.title"), Undo2],
    ["access_backoffice", STAFF_ROUTES.products, t("catalog.products.title"), Boxes],
    ["edit_catalog", STAFF_ROUTES.categories, t("catalog.categories.title"), Tags],
    ["edit_catalog", STAFF_ROUTES.promotions, t("promotions.title"), Tag],
    ["edit_content", STAFF_ROUTES.banners, t("banners.title"), Images],
    ["edit_content", STAFF_ROUTES.contents, t("content.title"), Megaphone],
    ["manage_shipping", STAFF_ROUTES.localities, t("localities.title"), MapPin],
    ["manage_waiting_list", STAFF_ROUTES.waitingList, t("waitingList.title"), Mail],
    ["manage_users", STAFF_ROUTES.users, t("staff.users.title"), Users],
    ["view_audit", STAFF_ROUTES.audit, t("staff.audit.title"), ClipboardList],
  ];
  const allowed = sections.filter(([permission]) =>
    permission.split(" ").some((one) => (staff.permissions as string[]).includes(one)),
  );

  return (
    <>
      <NextLink href={STAFF_ROUTES.home} prefetch={false} className={LINK}>
        <House aria-hidden className="size-indicator" />
        {t("staff.home.title")}
      </NextLink>
      {allowed.map(([, href, label, Icon]) => (
        <NextLink key={href} href={href} prefetch={false} className={LINK}>
          <Icon aria-hidden className="size-indicator" />
          {label}
        </NextLink>
      ))}
    </>
  );
}
