import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { TextLink } from "@/components/ui/link";
import { formatPrice } from "@/components/ui/price";
import { Spinner } from "@/components/ui/spinner";
import { AuthPage } from "@/features/auth/auth-page";
import { ROUTES } from "@/features/auth/routes";
import { readSessionToken } from "@/features/auth/session";
import { formatMoment } from "@/features/orders/format";
import { STORE_ROUTES } from "@/features/store/routes";
import { api, errorCode } from "@/lib/api/client";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("orders.own"))("title") };
}

async function Orders() {
  const token = await readSessionToken();
  if (!token) redirect(ROUTES.login);
  const { data, error } = await api(token).GET("/api/v1/users/me/orders");
  if (!data) {
    if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
    throw new Error("The orders could not be loaded");
  }
  const t = await getTranslations("orders");
  if (!data.length) return <p>{t("own.empty")}</p>;

  return (
    <ul className="flex flex-col divide-y divide-divider">
      {data.map((order) => (
        <li key={order.id} className="flex flex-col gap-1 py-3">
          <TextLink href={STORE_ROUTES.order(order.id, order.access_token)} prefetch={false}>
            {t("page.number", { number: order.number })}
          </TextLink>
          <span>{t(`page.status.${order.status}`)}</span>
          <span className="text-sm text-text-muted">
            {formatMoment(order.created_at)} · {formatPrice(order.total_cents)}
          </span>
        </li>
      ))}
    </ul>
  );
}

export default function OwnOrdersPage() {
  const t = useTranslations("orders.own");

  return (
    <AuthPage title={t("title")}>
      <Suspense fallback={<Spinner />}>
        <Orders />
      </Suspense>
    </AuthPage>
  );
}
