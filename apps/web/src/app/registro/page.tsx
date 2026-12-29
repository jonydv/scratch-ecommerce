import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Suspense } from "react";
import { TextLink } from "@/components/ui/link";
import { AuthPage } from "@/features/auth/auth-page";
import { GoogleSignIn } from "@/features/auth/google-sign-in";
import { RegisterForm } from "@/features/auth/register-form";
import { ROUTES } from "@/features/auth/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.register"))("title") };
}

export default function RegisterPage() {
  const t = useTranslations("auth.register");

  return (
    <AuthPage title={t("title")}>
      <RegisterForm />
      <Suspense>
        <GoogleSignIn />
      </Suspense>
      <TextLink href={ROUTES.login}>{t("haveAccount")}</TextLink>
    </AuthPage>
  );
}
