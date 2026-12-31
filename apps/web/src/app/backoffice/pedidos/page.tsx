import type { Metadata } from "next";
import NextLink from "next/link";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { buttonVariants } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { NativeTextField } from "@/components/ui/native-field";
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

const VIEWS = ["to_prepare", "ready", "in_transit", "problem", "all"] as const;
type View = (typeof VIEWS)[number];

function address(view: View, q: string, before?: string) {
  const query = new URLSearchParams({ ver: view, ...(q && { q }), ...(before && { before }) });
  return `${STAFF_ROUTES.orders}?${query}`;
}

async function Orders({ searchParams }: Pick<Props, "searchParams">) {
  const { client } = await requireStaff();
  const params = await searchParams;
  const view = VIEWS.find((name) => name === params.ver) ?? "all";
  const q = typeof params.q === "string" ? params.q.slice(0, 120) : "";
  const before = typeof params.before === "string" ? params.before : undefined;
  const { data } = await client.GET("/api/v1/staff/orders", {
    params: { query: { view, q, before } },
  });
  const t = await getTranslations("orders");
  if (!data) return <Alert variant="danger" title={t("staff.unavailable")} />;
  const money = data.items.some((order) => order.total_cents !== null);

  return (
    <>
      <nav aria-label={t("staff.filters")} className="flex flex-wrap gap-2">
        {VIEWS.map((name) => (
          <NextLink
            key={name}
            href={address(name, q)}
            prefetch={false}
            aria-current={name === view ? "page" : undefined}
            className={buttonVariants({ variant: name === view ? "primary" : "secondary" })}
          >
            {t(`staff.view.${name}`)} ({data.counts[name] ?? 0})
          </NextLink>
        ))}
      </nav>
      <form action={STAFF_ROUTES.orders} className="flex items-end gap-2">
        <input type="hidden" name="ver" value={view} />
        <NativeTextField key={q} label={t("staff.search")} name="q" defaultValue={q} />
        <button type="submit" className={buttonVariants({ variant: "secondary" })}>
          {t("staff.find")}
        </button>
      </form>
      {!data.items.length ? (
        <p>{t("staff.empty")}</p>
      ) : (
        <table className="w-full text-left">
          <caption className="sr-only">{t("staff.title")}</caption>
          <thead className="border-b border-border text-sm text-text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3 font-medium">
                {t("staff.column.order")}
              </th>
              <th scope="col" className="py-2 pr-3 font-medium">
                {t("staff.column.status")}
              </th>
              <th scope="col" className="hidden py-2 pr-3 font-medium md:table-cell">
                {t("staff.column.delivery")}
              </th>
              {money && (
                <th scope="col" className="hidden py-2 text-right font-medium sm:table-cell">
                  {t("staff.column.total")}
                </th>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-divider">
            {data.items.map((order) => (
              <tr key={order.id} className="align-top">
                <th scope="row" className="py-3 pr-3 font-normal">
                  <TextLink href={STAFF_ROUTES.order(order.id)} prefetch={false}>
                    {order.number}
                  </TextLink>
                  <span className="block">{order.full_name}</span>
                </th>
                <td className="py-3 pr-3">
                  <span className="font-semibold">{t(`staff.status.${order.status}`)}</span>
                  {order.withdrawn && (
                    <span className="block text-sm text-text-muted">{t("staff.withdrawn")}</span>
                  )}
                  {order.needs_review && (
                    <span className="block text-sm text-danger">{t("staff.review")}</span>
                  )}
                </td>
                <td className="hidden py-3 pr-3 md:table-cell">
                  {formatDay(order.delivery_date)}
                  <span className="block text-sm text-text-muted">{order.locality_name}</span>
                </td>
                {money && (
                  <td className="hidden py-3 text-right sm:table-cell">
                    {order.total_cents !== null && formatPrice(order.total_cents)}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Pagination nextHref={data.next_cursor ? address(view, q, data.next_cursor) : undefined} />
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
