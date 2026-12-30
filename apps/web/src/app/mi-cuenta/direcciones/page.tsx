import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { AddressForm, RemoveAddressForm } from "@/features/addresses/forms";
import { AuthPage } from "@/features/auth/auth-page";
import { ROUTES } from "@/features/auth/routes";
import { readSessionToken } from "@/features/auth/session";
import { pointOf } from "@/features/location/point";
import { api, errorCode } from "@/lib/api/client";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("addresses"))("title") };
}

async function Addresses() {
  const token = await readSessionToken();
  if (!token) redirect(ROUTES.login);

  const client = api(token);
  const [{ data, error }, { data: localities }] = await Promise.all([
    client.GET("/api/v1/users/me/addresses"),
    client.GET("/api/v1/store/delivery-options"),
  ]);
  if (!data || !localities) {
    if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
    throw new Error("The addresses could not be loaded");
  }
  const t = await getTranslations("addresses");

  return (
    <>
      {data.length === 0 && <p>{t("empty")}</p>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.map((address) => (
          <li key={address.id} className="flex flex-col items-start gap-1 py-3">
            <h2 className="font-semibold">
              {address.street} {address.number}
            </h2>
            <p className="text-sm">{address.locality_name || t("noDelivery")}</p>
            <p className="text-sm text-text-muted">{address.reference}</p>
            <p className="text-sm text-text-muted">{address.phone}</p>
            {pointOf(address) && <p className="text-sm">{t("withPoint")}</p>}
            <RemoveAddressForm id={address.id} street={`${address.street} ${address.number}`} />
          </li>
        ))}
      </ul>
      <h2 className="text-xl font-semibold">{t("new")}</h2>
      {/* A new key empties the form once the address is in the list. */}
      <AddressForm key={data.length} localities={localities} />
    </>
  );
}

export default function AddressesPage() {
  const t = useTranslations("addresses");

  return (
    <AuthPage title={t("title")}>
      <Suspense fallback={<Spinner />}>
        <Addresses />
      </Suspense>
    </AuthPage>
  );
}
