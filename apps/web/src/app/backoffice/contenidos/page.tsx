import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Alert } from "@/components/ui/alert";
import { NoticeForm, PageForm } from "@/features/content/forms";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("content"))("title") };
}

async function Contents() {
  const { client } = await requireStaff();
  const [{ data: notice }, { data: pages }] = await Promise.all([
    client.GET("/api/v1/staff/notice"),
    client.GET("/api/v1/staff/pages"),
  ]);
  const t = await getTranslations("content");
  if (!notice || !pages) return <Alert variant="danger" title={t("unavailable")} />;

  return (
    <>
      <section aria-labelledby="notice" className="flex flex-col gap-4">
        <h2 id="notice" className="text-xl font-semibold">
          {t("notice")}
        </h2>
        <NoticeForm notice={notice} />
      </section>
      <section aria-labelledby="pages" className="flex flex-col gap-2">
        <h2 id="pages" className="text-xl font-semibold">
          {t("pages")}
        </h2>
        {pages.map((page) => (
          <details key={page.slug} className="rounded-md border border-divider p-4">
            <summary className="min-h-control cursor-pointer font-semibold">
              {page.title} · {page.is_published ? t("isPublished") : t("isDraft")}
            </summary>
            <div className="pt-4">
              <PageForm page={page} />
            </div>
          </details>
        ))}
      </section>
    </>
  );
}

export default function ContentsPage() {
  const t = useTranslations("content");

  return (
    <Panel title={t("title")}>
      <Contents />
    </Panel>
  );
}
