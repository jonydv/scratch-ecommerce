import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { AuthPage } from "@/features/auth/auth-page";
import { ConfirmNewEmailForm } from "@/features/auth/confirm-new-email-form";
import { WithLinkToken } from "@/features/auth/link-token";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.confirmNewEmail"))("title") };
}

export default function ConfirmNewEmailPage({ searchParams }: PageProps<"/confirmar-email-nuevo">) {
  const t = useTranslations("auth.confirmNewEmail");

  return (
    <AuthPage title={t("title")}>
      <Suspense fallback={<Spinner />}>
        <WithLinkToken searchParams={searchParams}>
          {(token) => <ConfirmNewEmailForm token={token} />}
        </WithLinkToken>
      </Suspense>
    </AuthPage>
  );
}
