import { LoaderCircle } from "lucide-react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

/** Announces itself to screen readers: the animation alone says nothing to them. */
export function Spinner({ label, className }: { label?: string; className?: string }) {
  const t = useTranslations("ui");

  return (
    <span role="status" className={cn("inline-flex items-center", className)}>
      <LoaderCircle aria-hidden className="size-indicator animate-spin" />
      <span className="sr-only">{label ?? t("loading")}</span>
    </span>
  );
}
