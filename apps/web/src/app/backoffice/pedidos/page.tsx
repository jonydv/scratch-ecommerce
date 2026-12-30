import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Pagination } from "@/components/ui/pagination";
import { formatPrice } from "@/components/ui/price";
import { formatDay } from "@/features/orders/format";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("orders.staff"))("title") };
}

type Props = PageProps<"/backoffice/pedidos">;

async function Orders({ searchParams }: Pick<Props, "searchParams">) {
  const { client } = await requireStaff();
  const { before } = await searchParams;
  const cursor = typeof before === "string" ? before : undefined;
  const { data } = await client.GET("/api/v1/staff/orders", {
    params: { query: { before: cursor } },
  });
  const t = await getTranslations("orders");
  if (!data) return <Alert variant="danger" title={t("staff.unavailable")} />;
  if (!data.items.length) return <p>{t("staff.empty")}</p>;

  return (
    <>
      {cursor && <TextLink href={STAFF_ROUTES.orders}>{t("staff.newest")}</TextLink>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.items.map((order) => (
          <li key={order.id} className="flex flex-col gap-1 py-3">
            <TextLink href={STAFF_ROUTES.order(order.id)} prefetch={false}>
              {t("page.number", { number: order.number })} · {order.full_name}
            </TextLink>
            <span className="font-semibold">{t(`staff.status.${order.status}`)}</span>
            {order.needs_review && <span className="text-danger">{t("staff.review")}</span>}
            <span className="text-sm text-text-muted">
              {order.locality_name} · {formatDay(order.delivery_date)} ·{" "}
              {formatPrice(order.total_cents)}
            </span>
          </li>
        ))}
      </ul>
      <Pagination
        nextHref={
          data.next_cursor ? `${STAFF_ROUTES.orders}?before=${data.next_cursor}` : undefined
        }
      />
    </>
  );
}

export default function OrdersPage({ searchParams }: Props) {
  const t = useTranslations("orders.staff");

  return (
    <Panel title={t("title")}>
      <Orders searchParams={searchParams} />
    </Panel>
  );
}
