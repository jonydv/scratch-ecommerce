import type { ReactNode } from "react";
import { useTranslations } from "next-intl";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { ThemeToggle } from "@/features/theme/toggle";
import { StaffNav } from "./nav";

/** Frame of the backoffice pages. What depends on the session loads inside it. */
export function Panel({ title, children }: { title: string; children: ReactNode }) {
  const t = useTranslations("staff");

  return (
    <main data-area="backoffice" className="min-h-screen md:grid md:grid-cols-4 lg:grid-cols-5">
      <nav
        aria-label={t("navLabel")}
        className="flex gap-1 overflow-x-auto border-b border-divider bg-card p-3 md:flex-col md:border-r md:border-b-0 print:hidden"
      >
        <Suspense>
          <StaffNav />
        </Suspense>
      </nav>
      <div className="flex min-w-0 flex-col gap-6 px-4 py-6 md:col-span-3 md:px-8 lg:col-span-4">
        <div className="flex max-w-3xl items-center justify-between gap-4">
          <h1 className="text-3xl font-extrabold">{title}</h1>
          <ThemeToggle />
        </div>
        <div className="flex max-w-3xl flex-col gap-6">
          <Suspense fallback={<Spinner />}>{children}</Suspense>
        </div>
      </div>
    </main>
  );
}
