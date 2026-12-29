import { connection } from "next/server";
import { getTranslations } from "next-intl/server";
import { buttonVariants } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { ROUTES } from "./routes";

/** Offered only while the API has Google credentials. Render inside Suspense. */
export async function GoogleSignIn() {
  await connection();
  const { data } = await api().GET("/api/v1/auth/providers");
  if (!data?.google) return null;
  const t = await getTranslations("auth.google");

  return (
    // A plain link: it leaves the site, so there is nothing to prefetch.
    <a href={ROUTES.google} className={buttonVariants({ variant: "secondary" })}>
      {t("continue")}
    </a>
  );
}
