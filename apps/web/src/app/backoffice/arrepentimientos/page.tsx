import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { daysSince } from "@/features/returns/age";
import { ExchangeList } from "@/features/returns/exchange";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("returns.staff"))("title") };
}

async function Returns() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/returns");
  const t = await getTranslations();
  if (!data) return <Alert variant="danger" title={t("orders.staff.unavailable")} />;
  if (!data.length) return <p>{t("returns.staff.empty")}</p>;

  return (
    <table className="w-full text-left">
      <caption className="sr-only">{t("returns.staff.title")}</caption>
      <thead className="border-b border-border text-sm text-text-muted">
        <tr>
          <th scope="col" className="py-2 pr-3 font-medium">
            {t("returns.staff.column.procedure")}
          </th>
          <th scope="col" className="py-2 pr-3 font-medium">
            {t("returns.staff.column.state")}
          </th>
          <th scope="col" className="py-2 pr-3 font-medium">
            {t("returns.staff.column.next")}
          </th>
          <th scope="col" className="hidden py-2 font-medium sm:table-cell">
            {t("returns.staff.column.age")}
          </th>
        </tr>
      </thead>
      <tbody className="divide-y divide-divider">
        {data.map((item) => (
          <tr key={item.id} className="align-top">
            <th scope="row" className="py-3 pr-3 font-normal">
              <TextLink href={STAFF_ROUTES.order(item.order_id)} prefetch={false}>
                {item.number}
              </TextLink>
              <span className="block">{item.full_name}</span>
              <span className="block text-sm text-text-muted">
                {t("returns.staff.order", { number: item.order_number })}
              </span>
            </th>
            <td className="py-3 pr-3">{t(`returns.staff.status.${item.status}`)}</td>
            <td className="py-3 pr-3 font-semibold">{t(`returns.staff.step.${item.step}`)}</td>
            <td className="hidden py-3 sm:table-cell">
              {t("returns.staff.age", { days: daysSince(item.created_at) })}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function ReturnsPage() {
  const t = useTranslations("returns.staff");

  return (
    <Panel title={t("title")}>
      <Returns />
      <ExchangeList />
    </Panel>
  );
}
