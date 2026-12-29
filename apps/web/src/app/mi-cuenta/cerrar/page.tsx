import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { AuthPage } from "@/features/auth/auth-page";
import { CloseAccountForm } from "@/features/auth/close-account-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("auth.close"))("title") };
}

/** Holds no data of its own: the API checks the session and the password. */
export default function CloseAccountPage() {
  const t = useTranslations("auth.close");

  return (
    <AuthPage title={t("title")}>
      <CloseAccountForm />
    </AuthPage>
  );
}
