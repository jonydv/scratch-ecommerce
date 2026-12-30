import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { Spinner } from "@/components/ui/spinner";
import { api } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

type Props = PageProps<"/info/[slug]">;

async function findPage(params: Props["params"]) {
  const { slug } = await params;
  await connection();
  const { data } = await api().GET("/api/v1/store/pages/{slug}", {
    params: { path: { slug: slug as components["schemas"]["PageSlug"] } },
  });
  return data;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: (await findPage(params))?.title };
}

async function Content({ params }: Pick<Props, "params">) {
  const page = await findPage(params);
  if (!page) notFound();

  return (
    <>
      <h1 className="text-2xl font-semibold">{page.title}</h1>
      {/* Plain text: line breaks are kept and nothing is read as HTML. */}
      <p className="break-words whitespace-pre-line">{page.body}</p>
    </>
  );
}

export default function InfoPage({ params }: Props) {
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 px-4 py-8">
      <Suspense fallback={<Spinner />}>
        <Content params={params} />
      </Suspense>
    </main>
  );
}
