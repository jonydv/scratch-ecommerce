import NextLink from "next/link";
import { connection } from "next/server";
import { getTranslations } from "next-intl/server";
import { buttonVariants } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { cn } from "@/lib/utils";

// Below the md breakpoint of the tokens.
const PHONE = "(max-width: 767px)";

async function getBanners() {
  await connection();
  try {
    return (await api().GET("/api/v1/store/banners")).data ?? [];
  } catch {
    return [];
  }
}

/** Side by side, or slid by hand on a phone. Nothing moves on its own. */
export async function Banners() {
  const banners = await getBanners();
  if (!banners.length) return null;
  const t = await getTranslations("banners");
  const several = banners.length > 1;

  return (
    <section aria-label={t("storeLabel")}>
      <ul
        className={cn(
          // Several of them are slid with the finger on a phone.
          several
            ? "flex snap-x snap-mandatory overflow-x-auto p-1 md:grid md:overflow-visible md:p-0"
            : "grid",
          "gap-4",
          banners.length === 2 && "md:grid-cols-2",
          banners.length === 3 && "md:grid-cols-3",
        )}
      >
        {banners.map((banner, index) => (
          <li
            key={banner.id}
            className={cn(
              "flex flex-col overflow-hidden rounded-lg border border-divider bg-card",
              several && "w-4/5 shrink-0 snap-start md:w-auto",
            )}
          >
            <picture>
              {banner.narrow && (
                <source
                  media={PHONE}
                  srcSet={`/media/${banner.narrow.key}`}
                  width={banner.narrow.width}
                  height={banner.narrow.height}
                />
              )}
              <img
                src={`/media/${banner.wide.key}`}
                alt={banner.alt_text}
                width={banner.wide.width}
                height={banner.wide.height}
                loading={index === 0 ? "eager" : "lazy"}
                className={cn("h-auto w-full", several && "md:aspect-video md:object-cover")}
              />
            </picture>
            <div className="flex flex-1 flex-wrap items-center justify-between gap-3 p-4">
              <h2 className="text-xl font-bold">{banner.title}</h2>
              <NextLink href={banner.link} prefetch={false} className={buttonVariants()}>
                {banner.button}
              </NextLink>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
