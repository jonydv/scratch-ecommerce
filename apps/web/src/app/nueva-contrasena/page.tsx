import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { AuthPage } from "@/features/auth/auth-page";
import { WithLinkToken } from "@/features/auth/link-token";
import { ResetPasswordForm } from "@/features/auth/reset-password-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.reset"))("title") };
}

export default function ResetPasswordPage({ searchParams }: PageProps<"/nueva-contrasena">) {
  const t = useTranslations("auth.reset");

  return (
    <AuthPage title={t("title")}>
      <Suspense fallback={<Spinner />}>
        <WithLinkToken searchParams={searchParams}>
          {(token) => <ResetPasswordForm token={token} />}
        </WithLinkToken>
      </Suspense>
    </AuthPage>
  );
}
