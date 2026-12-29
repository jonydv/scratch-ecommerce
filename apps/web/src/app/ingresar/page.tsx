import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { TextLink } from "@/components/ui/link";
import { AuthPage } from "@/features/auth/auth-page";
import { GoogleError } from "@/features/auth/google-error";
import { GoogleSignIn } from "@/features/auth/google-sign-in";
import { LoginForm } from "@/features/auth/login-form";
import { ROUTES } from "@/features/auth/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.login"))("title") };
}

export default function LoginPage({ searchParams }: PageProps<"/ingresar">) {
  const t = useTranslations("auth.login");

  return (
    <AuthPage title={t("title")}>
      <Suspense>
        <GoogleError searchParams={searchParams} />
      </Suspense>
      <LoginForm />
      <Suspense>
        <GoogleSignIn />
      </Suspense>
      <div className="flex flex-col items-start gap-3">
        <TextLink href={ROUTES.forgotPassword}>{t("forgot")}</TextLink>
        <TextLink href={ROUTES.register}>{t("noAccount")}</TextLink>
      </div>
    </AuthPage>
  );
}
