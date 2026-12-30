import { getTranslations } from "next-intl/server";
import { TextLink } from "@/components/ui/link";
import { requireStaff } from "./current";
import { STAFF_ROUTES } from "./routes";

/** What is still missing before the store can open, taken from what is loaded. */
export async function Pending() {
  const { client } = await requireStaff();
  const [{ data: localities }, { data: pages }] = await Promise.all([
    client.GET("/api/v1/staff/localities"),
    client.GET("/api/v1/staff/pages"),
  ]);
  const t = await getTranslations("staff.pending");
  const withoutFee = localities?.filter((l) => l.is_active && l.fee_cents === null).length ?? 0;
  const drafts = pages?.filter((page) => !page.is_published).length ?? 0;
  const tasks = [
    { count: withoutFee, href: STAFF_ROUTES.localities, label: t("fees", { n: withoutFee }) },
    { count: drafts, href: STAFF_ROUTES.contents, label: t("pages", { n: drafts }) },
  ].filter((task) => task.count > 0);
  if (!tasks.length) return null;

  return (
    <section
      aria-labelledby="pending"
      className="flex flex-col gap-2 rounded-lg border border-divider bg-card p-4"
    >
      <h2 id="pending" className="text-xl font-bold">
        {t("title")}
      </h2>
      <ul className="flex flex-col">
        {tasks.map((task) => (
          <li key={task.href}>
            <TextLink href={task.href} prefetch={false} className="flex min-h-control items-center">
              {task.label}
            </TextLink>
          </li>
        ))}
      </ul>
    </section>
  );
}
