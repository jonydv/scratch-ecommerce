import { ChevronLeft, ChevronRight } from "lucide-react";
import NextLink from "next/link";
import { useTranslations } from "next-intl";
import { buttonVariants } from "./button";

type PaginationProps = {
  /** Undefined on the first page. */
  previousHref?: string;
  /** Undefined on the last page. */
  nextHref?: string;
};

/**
 * Previous and next only: the API paginates by cursor, so there are no page numbers.
 * Real links, so that search engines can follow them.
 */
export function Pagination({ previousHref, nextHref }: PaginationProps) {
  const t = useTranslations("ui.pagination");

  if (!previousHref && !nextHref) return null;

  const className = buttonVariants({ variant: "secondary" });

  return (
    <nav aria-label={t("label")} className="flex justify-between gap-4">
      {previousHref ? (
        <NextLink href={previousHref} rel="prev" className={className}>
          <ChevronLeft aria-hidden className="size-indicator" />
          {t("previous")}
        </NextLink>
      ) : (
        <span />
      )}
      {nextHref && (
        <NextLink href={nextHref} rel="next" className={className}>
          {t("next")}
          <ChevronRight aria-hidden className="size-indicator" />
        </NextLink>
      )}
    </nav>
  );
}
