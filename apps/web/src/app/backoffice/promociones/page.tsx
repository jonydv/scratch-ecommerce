import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { formatPrice } from "@/components/ui/price";
import { EndPromotionForm, PromotionForm } from "@/features/promotions/forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { LOCALE } from "@/i18n/config";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("promotions"))("title") };
}

const day = new Intl.DateTimeFormat(LOCALE, { dateStyle: "short", timeZone: "UTC" });

async function Promotions() {
  const { staff, client } = await requireStaff();
  const [{ data }, { data: products }, { data: categories }] = await Promise.all([
    client.GET("/api/v1/staff/promotions"),
    client.GET("/api/v1/staff/products"),
    client.GET("/api/v1/staff/categories"),
  ]);
  const t = await getTranslations("promotions");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  const targets = [
    ...(categories ?? []).map((c) => ({
      value: `category:${c.id}`,
      label: t("categoryTarget", { name: c.name }),
    })),
    // The newest page of products. A search here comes with the backoffice redesign.
    ...(products?.items ?? []).map((p) => ({ value: `product:${p.id}`, label: p.name })),
  ];
  const names = new Map(targets.map((target) => [target.value, target.label]));

  return (
    <>
      {data.length === 0 && <p>{t("empty")}</p>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.map((promotion) => (
          <li key={promotion.id} className="flex flex-col items-start gap-2 py-3">
            <h2 className="font-semibold">{promotion.name}</h2>
            <p className="text-sm text-text-muted">
              {names.get(`${promotion.scope}:${promotion.target_id}`)} ·{" "}
              {promotion.kind === "percent"
                ? t("off", { value: promotion.value })
                : formatPrice(promotion.value)}{" "}
              ·{" "}
              {t("period", {
                from: day.format(new Date(promotion.first_day)),
                to: day.format(new Date(promotion.last_day)),
              })}
              {promotion.ended && ` · ${t("ended")}`}
            </p>
            {!promotion.ended && staff.permissions.includes("edit_catalog") && (
              <EndPromotionForm id={promotion.id} name={promotion.name} />
            )}
          </li>
        ))}
      </ul>
      {staff.permissions.includes("edit_catalog") && (
        <section aria-labelledby="new" className="flex flex-col gap-4">
          <h2 id="new" className="text-xl font-semibold">
            {t("new")}
          </h2>
          <PromotionForm targets={targets} />
        </section>
      )}
    </>
  );
}

export default function PromotionsPage() {
  const t = useTranslations("promotions");

  return (
    <Panel title={t("title")}>
      <Promotions />
    </Panel>
  );
}
