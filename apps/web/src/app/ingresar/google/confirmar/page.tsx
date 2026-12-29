import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { AuthPage } from "@/features/auth/auth-page";
import { LinkGoogleForm } from "@/features/auth/link-google-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.google"))("linkTitle") };
}

export default function LinkGooglePage() {
  const t = useTranslations("auth.google");

  return (
    <AuthPage title={t("linkTitle")}>
      <LinkGoogleForm />
    </AuthPage>
  );
}
