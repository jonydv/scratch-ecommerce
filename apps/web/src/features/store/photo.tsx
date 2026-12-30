import { ImageOff } from "lucide-react";
import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

type Props = { imageKey: string | null; alt: string; eager?: boolean; className?: string };

/**
 * A square photo, or a placeholder. The API already stores them small and in WebP,
 * so the plain element is enough and adds no script.
 */
export function Photo({ imageKey, alt, eager, className }: Props) {
  const t = useTranslations("store");
  const box = cn("aspect-square w-full bg-surface", className);

  if (!imageKey) {
    return (
      <span className={cn(box, "flex flex-col items-center justify-center gap-1 text-text-muted")}>
        <ImageOff aria-hidden className="size-indicator" />
        <span className="text-sm">{t("noPhoto")}</span>
      </span>
    );
  }
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={`/media/${imageKey}`}
      alt={alt}
      width={800}
      height={800}
      loading={eager ? "eager" : "lazy"}
      className={cn(box, "object-contain")}
    />
  );
}
