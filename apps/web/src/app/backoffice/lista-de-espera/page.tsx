import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Pagination } from "@/components/ui/pagination";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { STAFF_ROUTES } from "@/features/staff/routes";
import { RemoveForm } from "@/features/waiting-list/remove-form";
import { LOCALE, STORE_TIME_ZONE } from "@/i18n/config";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("waitingList"))("title") };
}

const dateFormat = new Intl.DateTimeFormat(LOCALE, {
  dateStyle: "short",
  timeZone: STORE_TIME_ZONE,
});

type Props = PageProps<"/backoffice/lista-de-espera">;

async function Entries({ searchParams }: Pick<Props, "searchParams">) {
  const { client } = await requireStaff();
  const { before } = await searchParams;
  const cursor = typeof before === "string" ? before : undefined;
  const { data } = await client.GET("/api/v1/staff/waiting-list", {
    params: { query: { before: cursor } },
  });
  const t = await getTranslations("waitingList");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  return (
    <>
      <p>{t("total", { count: data.total })}</p>
      {cursor && <TextLink href={STAFF_ROUTES.waitingList}>{t("newest")}</TextLink>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.items.map((entry) => (
          <li key={entry.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
            <p className="break-all">
              {entry.email} · {dateFormat.format(new Date(entry.created_at))}
            </p>
            <RemoveForm entryId={entry.id} email={entry.email} />
          </li>
        ))}
      </ul>
      <Pagination
        nextHref={
          data.next_cursor ? `${STAFF_ROUTES.waitingList}?before=${data.next_cursor}` : undefined
        }
      />
    </>
  );
}

export default function WaitingListPage({ searchParams }: Props) {
  const t = useTranslations("waitingList");

  return (
    <Panel title={t("title")}>
      <Entries searchParams={searchParams} />
    </Panel>
  );
}
