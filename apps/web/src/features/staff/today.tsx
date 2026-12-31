import { getTranslations } from "next-intl/server";
import { TextLink } from "@/components/ui/link";
import { variantName } from "@/features/store/variants";
import { requireStaff } from "./current";
import { STAFF_ROUTES } from "./routes";

const CARD = "flex flex-col gap-2 rounded-lg border border-divider bg-card p-4";
const ITEM = "flex min-h-control items-center";

/** What is waiting for someone today. The API leaves out what the person may not see. */
export async function Today() {
  const { client } = await requireStaff();
  const [orders, returns, exchanges, stock] = await Promise.all([
    client.GET("/api/v1/staff/orders", { params: { query: { view: "problem" } } }),
    client.GET("/api/v1/staff/returns"),
    client.GET("/api/v1/staff/exchanges"),
    client.GET("/api/v1/staff/stock-alerts"),
  ]);
  const t = await getTranslations("staff.today");
  const counts = orders.data?.counts;
  const openReturns = returns.data?.filter((item) => item.step !== "none").length ?? 0;
  const openExchanges =
    exchanges.data?.filter((item) => ["scheduled", "handed_over"].includes(item.status)).length ??
    0;
  const view = (name: string) => `${STAFF_ROUTES.orders}?ver=${name}`;
  const tasks = [
    { id: "problem", count: counts?.problem ?? 0, href: view("problem") },
    { id: "toPrepare", count: counts?.to_prepare ?? 0, href: view("to_prepare") },
    { id: "ready", count: counts?.ready ?? 0, href: view("ready") },
    { id: "returns", count: openReturns, href: STAFF_ROUTES.returns },
    { id: "exchanges", count: openExchanges, href: STAFF_ROUTES.returns },
  ] as const;
  const waiting = tasks.filter((task) => task.count > 0);
  const low = stock.data ?? [];

  return (
    <>
      <section aria-labelledby="today" className={CARD}>
        <h2 id="today" className="text-xl font-bold">
          {t("title")}
        </h2>
        {waiting.length === 0 && <p>{t("nothing")}</p>}
        <ul className="flex flex-col">
          {waiting.map((task) => (
            <li key={task.id}>
              <TextLink href={task.href} prefetch={false} className={ITEM}>
                {t(task.id, { n: task.count })}
              </TextLink>
            </li>
          ))}
        </ul>
      </section>
      {low.length > 0 && (
        <section aria-labelledby="low-stock" className={CARD}>
          <h2 id="low-stock" className="text-xl font-bold">
            {t("lowStock")}
          </h2>
          <ul className="flex flex-col">
            {low.map((item) => (
              <li key={`${item.product_id}-${variantName(item.option_values)}`}>
                <TextLink
                  href={STAFF_ROUTES.product(item.product_id)}
                  prefetch={false}
                  className={ITEM}
                >
                  {t("left", {
                    product: item.product_name,
                    variant: variantName(item.option_values),
                    n: item.available,
                  })}
                </TextLink>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
