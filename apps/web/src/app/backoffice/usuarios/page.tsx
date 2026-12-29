import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { TextLink } from "@/components/ui/link";
import { Pagination } from "@/components/ui/pagination";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { RolesForm } from "@/features/staff/roles-form";
import { STAFF_ROUTES } from "@/features/staff/routes";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("staff.users"))("title") };
}

type Props = PageProps<"/backoffice/usuarios">;

async function Users({ searchParams }: Pick<Props, "searchParams">) {
  const { client } = await requireStaff();
  const { before } = await searchParams;
  const cursor = typeof before === "string" ? before : undefined;
  const { data } = await client.GET("/api/v1/staff/users", {
    params: { query: { before: cursor } },
  });
  const t = await getTranslations("staff.users");
  if (!data) return <Alert variant="danger" title={t("unavailable")} />;

  return (
    <>
      {cursor && <TextLink href={STAFF_ROUTES.users}>{t("newest")}</TextLink>}
      <ul className="flex flex-col divide-y divide-divider">
        {data.items.map((account) => (
          <li key={account.id} className="flex flex-col gap-2 py-4">
            <h2 className="text-lg font-semibold">{account.full_name}</h2>
            <p className="break-all text-text-muted">{account.email}</p>
            {account.email_verified ? (
              <RolesForm userId={account.id} name={account.full_name} roles={account.roles} />
            ) : (
              <p className="text-sm">{t("unverified")}</p>
            )}
          </li>
        ))}
      </ul>
      <Pagination
        nextHref={data.next_cursor ? `${STAFF_ROUTES.users}?before=${data.next_cursor}` : undefined}
      />
    </>
  );
}

export default function UsersPage({ searchParams }: Props) {
  const t = useTranslations("staff.users");

  return (
    <Panel title={t("title")}>
      <Users searchParams={searchParams} />
    </Panel>
  );
}
