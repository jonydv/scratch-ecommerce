import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { ClosureForm, RemoveClosureForm } from "@/features/shipping/closure-forms";
import { LocalityForm } from "@/features/shipping/locality-form";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { LOCALE } from "@/i18n/config";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("localities"))("title") };
}

// The API sends a calendar date, so it is read and written in the same zone.
const dayFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: "long", timeZone: "UTC" });

async function Localities() {
  const { staff, client } = await requireStaff();
  const [{ data }, { data: closures }] = await Promise.all([
    client.GET("/api/v1/staff/localities"),
    client.GET("/api/v1/staff/delivery-closures"),
  ]);
  const t = await getTranslations("localities");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  const canEdit = staff.permissions.includes("manage_shipping");

  return (
    <>
      <ul className="flex flex-col gap-2">
        {data.map((locality) => (
          <li key={locality.id}>
            <details className="rounded-md border border-divider p-4">
              <summary className="min-h-control cursor-pointer font-semibold">
                {locality.name}
                {locality.fee_cents === null && ` · ${t("noFee")}`}
              </summary>
              <div className="pt-4">
                <LocalityForm locality={locality} />
              </div>
            </details>
          </li>
        ))}
      </ul>
      <section aria-labelledby="closures" className="flex flex-col gap-4">
        <h2 id="closures" className="text-xl font-bold">
          {t("closures.title")}
        </h2>
        {!closures?.length && <p>{t("closures.empty")}</p>}
        <ul className="flex flex-col divide-y divide-divider">
          {closures?.map((closure) => {
            const day = dayFormat.format(new Date(closure.day));
            return (
              <li key={closure.id} className="flex flex-col items-start gap-2 py-3">
                <p>
                  <span className="font-semibold">{day}</span>
                  {closure.note && ` · ${closure.note}`}
                </p>
                {canEdit && <RemoveClosureForm id={closure.id} day={day} />}
              </li>
            );
          })}
        </ul>
        {canEdit && <ClosureForm key={closures?.length} />}
      </section>
    </>
  );
}

export default function LocalitiesPage() {
  const t = useTranslations("localities");

  return (
    <Panel title={t("title")}>
      <Localities />
    </Panel>
  );
}
