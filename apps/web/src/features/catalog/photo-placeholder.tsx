import { ImageOff } from "lucide-react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

/** Stands where a product has no photo yet. */
export function PhotoPlaceholder({ className }: { className?: string }) {
  const t = useTranslations("catalog.photos");

  return (
    <div
      className={cn(
        "flex aspect-square flex-col items-center justify-center gap-1 rounded-md border border-divider bg-surface text-text-muted",
        className,
      )}
    >
      <ImageOff aria-hidden className="size-indicator" />
      <span className="text-sm">{t("none")}</span>
    </div>
  );
}
