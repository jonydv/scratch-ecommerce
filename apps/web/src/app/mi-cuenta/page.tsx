import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Button } from "@/components/ui/button";
import { TextLink } from "@/components/ui/link";
import { Spinner } from "@/components/ui/spinner";
import { logoutAction } from "@/features/auth/actions";
import { AuthPage } from "@/features/auth/auth-page";
import { ChangeEmailForm } from "@/features/auth/change-email-form";
import { ChangePasswordForm } from "@/features/auth/change-password-form";
import { ROUTES } from "@/features/auth/routes";
import { readSessionToken } from "@/features/auth/session";
import { api, errorCode } from "@/lib/api/client";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.account"))("title") };
}

async function Account() {
  const token = await readSessionToken();
  if (!token) redirect(ROUTES.login);

  const { data, error } = await api(token).GET("/api/v1/users/me");
  if (!data) {
    if (errorCode(error) === "SESSION_EXPIRED") redirect(ROUTES.login);
    throw new Error("The account could not be loaded");
  }
  const t = await getTranslations("auth.account");

  return (
    <>
      <dl className="flex flex-col gap-1">
        <dt className="text-sm text-text-muted">{t("name")}</dt>
        <dd>{data.full_name}</dd>
        <dt className="text-sm text-text-muted">{t("email")}</dt>
        <dd>{data.email}</dd>
      </dl>
      <TextLink href={ROUTES.orders} prefetch={false}>
        {(await getTranslations("orders.own"))("title")}
      </TextLink>
      <TextLink href={ROUTES.addresses} prefetch={false}>
        {(await getTranslations("addresses"))("title")}
      </TextLink>
      <h2 className="text-xl font-semibold">{t("emailTitle")}</h2>
      <ChangeEmailForm />
      <h2 className="text-xl font-semibold">{t("passwordTitle")}</h2>
      <ChangePasswordForm />
      <form action={logoutAction}>
        <Button type="submit" variant="ghost">
          {t("logout")}
        </Button>
      </form>
      <TextLink href={ROUTES.closeAccount} prefetch={false}>
        {t("close")}
      </TextLink>
    </>
  );
}

export default function AccountPage() {
  const t = useTranslations("auth.account");

  return (
    <AuthPage title={t("title")}>
      <Suspense fallback={<Spinner />}>
        <Account />
      </Suspense>
    </AuthPage>
  );
}
