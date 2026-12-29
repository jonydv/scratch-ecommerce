import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

type Need = "required" | "publish" | "publishByCategory" | "optional";

/** Says in words how much a field is needed, next to its name. */
export function FieldLabel({ need, children }: { need: Need; children: ReactNode }) {
  const t = useTranslations("catalog.need");

  return (
    <>
      {children} <span className="font-normal text-text-muted">({t(need)})</span>
    </>
  );
}
