import type { ReactNode } from "react";

/** The narrow card shared by the account pages. */
export function AuthPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="mx-auto max-w-md px-4 py-8">
      <div className="flex flex-col gap-6 rounded-lg border border-divider bg-card p-6">
        <h1 className="text-3xl font-extrabold">{title}</h1>
        {children}
      </div>
    </main>
  );
}
