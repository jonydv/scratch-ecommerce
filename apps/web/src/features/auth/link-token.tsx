import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { Alert } from "@/components/ui/alert";

type Props = {
  searchParams: Promise<{ token?: string | string[] }>;
  children: (token: string) => ReactNode;
};

/** Reads the token of an email link. Rendered inside Suspense: it depends on the request. */
export async function WithLinkToken({ searchParams, children }: Props) {
  const { token } = await searchParams;

  if (typeof token !== "string" || !token) {
    const t = await getTranslations("errors");
    return <Alert variant="danger" title={t("INVALID_OR_EXPIRED_LINK")} />;
  }
  return children(token);
}
