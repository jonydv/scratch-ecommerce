import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { TextLink } from "@/components/ui/link";
import { AuthPage } from "@/features/auth/auth-page";
import { ForgotPasswordForm } from "@/features/auth/forgot-password-form";
import { ROUTES } from "@/features/auth/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.forgot"))("title") };
}

export default function ForgotPasswordPage() {
  const t = useTranslations("auth.forgot");

  return (
    <AuthPage title={t("title")}>
      <ForgotPasswordForm />
      <TextLink href={ROUTES.login}>{t("backToLogin")}</TextLink>
    </AuthPage>
  );
}
