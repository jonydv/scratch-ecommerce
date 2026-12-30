import type { Metadata } from "next";
import Image from "next/image";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { MAX_BANNERS } from "@/features/banners/constants";
import {
  EditBannerForm,
  MoveBannerForm,
  NewBannerForm,
  RemoveBanner,
} from "@/features/banners/forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("banners"))("title") };
}

async function Banners() {
  const { staff, client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/banners");
  const t = await getTranslations("banners");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;
  const canEdit = staff.permissions.includes("edit_content");

  return (
    <>
      {data.length === 0 && <p>{t("empty")}</p>}
      <ul className="flex flex-col gap-4">
        {data.map((banner, index) => (
          <li
            key={banner.id}
            className="flex flex-col items-start gap-3 rounded-lg border border-divider bg-card p-4"
          >
            <Image
              src={`/media/${banner.wide.key}`}
              alt={banner.alt_text}
              width={banner.wide.width}
              height={banner.wide.height}
              unoptimized
              className="h-auto w-full rounded-md"
            />
            <h2 className="text-xl font-bold">{banner.title}</h2>
            <p className="text-sm text-text-muted">
              {banner.running ? t("running") : t("notRunning")}
              {!banner.narrow && ` · ${t("noNarrow")}`}
            </p>
            {canEdit && (
              <>
                <details className="w-full">
                  <summary className="min-h-control cursor-pointer font-semibold">
                    {t("edit")}
                  </summary>
                  <div className="pt-4">
                    <EditBannerForm banner={banner} />
                  </div>
                </details>
                {index > 0 && <MoveBannerForm banner={banner} />}
                <RemoveBanner banner={banner} />
              </>
            )}
          </li>
        ))}
      </ul>
      {canEdit && data.length < MAX_BANNERS && (
        <section aria-labelledby="new" className="flex flex-col gap-4">
          <h2 id="new" className="text-xl font-bold">
            {t("new")}
          </h2>
          {/* A new key empties the form once the banner is in the list. */}
          <NewBannerForm key={data.length} />
        </section>
      )}
    </>
  );
}

export default function BannersPage() {
  const t = useTranslations("banners");

  return (
    <Panel title={t("title")}>
      <Banners />
    </Panel>
  );
}
