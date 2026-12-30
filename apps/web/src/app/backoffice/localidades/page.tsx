import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { LocalityForm } from "@/features/shipping/locality-form";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("localities"))("title") };
}

async function Localities() {
  const { client } = await requireStaff();
  const { data } = await client.GET("/api/v1/staff/localities");
  const t = await getTranslations("localities");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  return (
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
