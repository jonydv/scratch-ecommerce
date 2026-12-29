import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";

/** Shown when Google sends the person back without a session. Render inside Suspense. */
export async function GoogleError({
  searchParams,
}: {
  searchParams: Promise<{ error?: string | string[] }>;
}) {
  if ((await searchParams).error !== "google") return null;
  const t = await getTranslations("errors");
  return <Alert variant="danger" title={t("GOOGLE_SIGN_IN_FAILED")} />;
}
