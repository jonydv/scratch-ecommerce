import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Alert } from "@/components/ui/alert";
import { buttonVariants } from "@/components/ui/button";
import { formatPrice } from "@/components/ui/price";
import { Spinner } from "@/components/ui/spinner";
import { formatDay, formatMoment } from "@/features/orders/format";
import { OrderSummary } from "@/features/orders/summary";
import { OrderReturn } from "@/features/returns/order-return";
import { STORE_ROUTES } from "@/features/store/routes";
import { api } from "@/lib/api/client";

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: (await getTranslations("orders.page"))("title"),
    robots: { index: false, follow: false },
    // The address of this page opens the order: other sites must not receive it.
    referrer: "no-referrer",
  };
}

type Props = PageProps<"/pedido/[orderId]/[token]">;

async function Order({ params }: Pick<Props, "params">) {
  const { orderId, token } = await params;
  const { data, response } = await api().GET("/api/v1/store/orders/{order_id}", {
    params: { path: { order_id: orderId }, header: { "x-order-token": token } },
  });
  const t = await getTranslations("orders.page");
  const { data: returns } = await api().GET("/api/v1/store/orders/{order_id}/return", {
    params: { path: { order_id: orderId }, header: { "x-order-token": token } },
  });
  if (response.status === 404 || response.status === 422) notFound();
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;
  const { payment, status } = data;
  const waiting = status === "pending_payment";
  const expired = status === "expired";
  const odd = (waiting || expired) && !!payment?.received_cents;
  // Once taken back, nothing is on its way to the customer any more.
  const kept = !returns?.request;
  const onItsWay = kept && (status === "paid" || status === "preparing" || status === "in_transit");

  return (
    <>
      <h1 className="text-3xl font-extrabold">{t("number", { number: data.number })}</h1>
      <Alert
        variant={
          status === "paid" || status === "delivered"
            ? "success"
            : expired || ["delivery_failed", "returned", "cancelled"].includes(status)
              ? "warning"
              : "info"
        }
        title={t(`status.${status}`)}
      />
      {kept && status === "delivery_failed" && (
        <p>{t("again", { date: formatDay(data.delivery_date) })}</p>
      )}
      {onItsWay && (
        <p>{t("arrives", { locality: data.locality_name, date: formatDay(data.delivery_date) })}</p>
      )}
      {odd && (
        <Alert
          variant="warning"
          title={t("otherAmount", { amount: formatPrice(payment.received_cents) })}
        />
      )}
      {waiting && payment && !odd && (
        <section
          aria-labelledby="transfer"
          className="flex flex-col gap-3 rounded-lg border border-divider bg-card p-4"
        >
          <h2 id="transfer" className="text-xl font-bold">
            {t("transfer")}
          </h2>
          {payment.cvu ? (
            <>
              <dl className="flex flex-col gap-2">
                <dt className="text-sm text-text-muted">{t("amount")}</dt>
                <dd className="font-display text-2xl font-bold">
                  {formatPrice(payment.amount_cents)}
                </dd>
                <dt className="text-sm text-text-muted">{t("alias")}</dt>
                <dd className="text-lg font-semibold break-all select-all">{payment.alias}</dd>
                <dt className="text-sm text-text-muted">{t("cvu")}</dt>
                <dd className="text-lg font-semibold break-all select-all">{payment.cvu}</dd>
              </dl>
              <p>{t("exact", { deadline: formatMoment(payment.expires_at) })}</p>
            </>
          ) : (
            <p>{t("preparing")}</p>
          )}
          {/* A full load, so that the API asks the provider again. */}
          <a
            href={STORE_ROUTES.order(orderId, token)}
            className={buttonVariants({ variant: "secondary" })}
          >
            {t("check")}
          </a>
        </section>
      )}
      <section aria-labelledby="summary" className="flex flex-col gap-3">
        <h2 id="summary" className="text-xl font-bold">
          {t("summary")}
        </h2>
        <OrderSummary
          lines={data.items}
          subtotal={data.subtotal_cents}
          shipping={data.shipping_cents}
        />
      </section>
      {returns && <OrderReturn orderId={orderId} token={token} {...returns} />}
      <p className="text-sm text-text-muted">{t("keep")}</p>
    </>
  );
}

export default function OrderPage({ params }: Props) {
  return (
    <main className="mx-auto flex max-w-xl flex-col gap-6 px-4 py-8">
      <Suspense fallback={<Spinner />}>
        <Order params={params} />
      </Suspense>
    </main>
  );
}
