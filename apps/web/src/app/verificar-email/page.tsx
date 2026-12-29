import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { AuthPage } from "@/features/auth/auth-page";
import { WithLinkToken } from "@/features/auth/link-token";
import { VerifyEmailForm } from "@/features/auth/verify-email-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.verify"))("title") };
}

export default function VerifyEmailPage({ searchParams }: PageProps<"/verificar-email">) {
  const t = useTranslations("auth.verify");

  return (
    <AuthPage title={t("title")}>
      <Suspense fallback={<Spinner />}>
        <WithLinkToken searchParams={searchParams}>
          {(token) => <VerifyEmailForm token={token} />}
        </WithLinkToken>
      </Suspense>
    </AuthPage>
  );
}
