import { api } from "@/lib/api/client";

const PICTURE_FILE = /^(wide|narrow)\.webp$/;
const UUID = /^[0-9a-f-]{36}$/;
// A picture is never changed: a new banner gets a new address.
const CACHE = "public, max-age=31536000, immutable";

/** The browser talks only to Next.js, so the pictures kept by the API pass through here. */
export async function GET(_: Request, context: RouteContext<"/media/banners/[bannerId]/[file]">) {
  const { bannerId, file } = await context.params;
  const size = PICTURE_FILE.exec(file)?.[1] as "wide" | "narrow" | undefined;
  if (!size || !UUID.test(bannerId)) return new Response(null, { status: 404 });

  const { response } = await api().GET("/api/v1/media/banners/{banner_id}/{size}.webp", {
    params: { path: { banner_id: bannerId, size } },
    parseAs: "stream",
  });
  if (!response.ok) return new Response(null, { status: 404 });

  return new Response(response.body, {
    headers: { "Content-Type": "image/webp", "Cache-Control": CACHE },
  });
}
