import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { AuthPage } from "@/features/auth/auth-page";
import { SignInForm } from "@/features/staff/sign-in-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("staff.signIn"))("title") };
}

export default function StaffSignInPage() {
  const t = useTranslations("staff.signIn");

  return (
    <AuthPage title={t("title")}>
      <SignInForm />
    </AuthPage>
  );
}
