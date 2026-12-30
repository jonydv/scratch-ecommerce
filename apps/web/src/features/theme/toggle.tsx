import { SunMoon } from "lucide-react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

/** Switches between light and dark. The inline script of the layout does the work. */
export function ThemeToggle({ className }: { className?: string }) {
  const t = useTranslations("theme");

  return (
    <button
      type="button"
      data-theme-toggle
      aria-label={t("toggle")}
      title={t("toggle")}
      className={cn(
        "flex size-control shrink-0 cursor-pointer items-center justify-center rounded-full border border-divider bg-card",
        className,
      )}
    >
      <SunMoon aria-hidden className="size-indicator" />
    </button>
  );
}
