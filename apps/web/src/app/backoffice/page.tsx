import type { Metadata } from "next";
import { useTranslations } from "next-intl";
import { getTranslations } from "next-intl/server";
import { Button } from "@/components/ui/button";
import { staffLogoutAction } from "@/features/staff/actions";
import { requireStaff } from "@/features/staff/current";
import { Panel } from "@/features/staff/panel";
import { Pending } from "@/features/staff/pending";
import { Today } from "@/features/staff/today";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getTranslations("staff.home"))("title") };
}

async function Home() {
  const { staff } = await requireStaff();
  const t = await getTranslations("staff.home");

  return (
    <>
      <p>{t("signedInAs", { name: staff.full_name })}</p>
      <Today />
      <Pending />
      <form action={staffLogoutAction}>
        <Button type="submit" variant="secondary">
          {t("logout")}
        </Button>
      </form>
    </>
  );
}

export default function BackofficePage() {
  const t = useTranslations("staff.home");

  return (
    <Panel title={t("title")}>
      <Home />
    </Panel>
  );
}
