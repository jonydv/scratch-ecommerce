import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Pagination } from "@/components/ui/pagination";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { LOCALE, STORE_TIME_ZONE } from "@/i18n/config";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("staff.audit"))("title") };
}

const dateFormat = new Intl.DateTimeFormat(LOCALE, {
  dateStyle: "short",
  timeStyle: "medium",
  timeZone: STORE_TIME_ZONE,
});

type Props = PageProps<"/backoffice/auditoria">;

/** The record is technical: actions and identifiers are shown as stored. */
async function Entries({ searchParams }: Pick<Props, "searchParams">) {
  const { client } = await requireStaff();
  const { before } = await searchParams;
  const cursor = typeof before === "string" ? before : undefined;
  const { data } = await client.GET("/api/v1/staff/audit-entries", {
    params: { query: { before: cursor } },
  });
  const t = await getTranslations("staff.audit");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  return (
    <>
      {cursor && <TextLink href={STAFF_ROUTES.audit}>{t("newest")}</TextLink>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.items.map((entry) => (
          <li key={entry.id} className="flex flex-col gap-1 py-3 text-sm break-all">
            <p className="font-semibold">{entry.action}</p>
            <p>
              <time dateTime={entry.created_at}>
                {dateFormat.format(new Date(entry.created_at))}
              </time>
            </p>
            <p>
              {t("actor", { type: t(`actorTypes.${entry.actor_type}`), id: entry.actor_id ?? "-" })}
            </p>
            <p>{t("entity", { type: entry.entity_type, id: entry.entity_id })}</p>
            {entry.before && <p>{t("before", { value: JSON.stringify(entry.before) })}</p>}
            {entry.after && <p>{t("after", { value: JSON.stringify(entry.after) })}</p>}
          </li>
        ))}
      </ul>
      <Pagination
        nextHref={data.next_cursor ? `${STAFF_ROUTES.audit}?before=${data.next_cursor}` : undefined}
      />
    </>
  );
}

export default function AuditPage({ searchParams }: Props) {
  const t = useTranslations("staff.audit");

  return (
    <Panel title={t("title")}>
      <Entries searchParams={searchParams} />
    </Panel>
  );
}
