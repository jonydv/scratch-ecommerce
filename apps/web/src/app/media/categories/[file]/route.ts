import { api } from "@/lib/api/client";

const PICTURE_FILE = /^([0-9a-f-]{36})\.webp$/;
// A picture is never changed: a new one gets a new address.
const CACHE = "public, max-age=31536000, immutable";

/** The browser talks only to Next.js, so the pictures kept by the API pass through here. */
export async function GET(_: Request, context: RouteContext<"/media/categories/[file]">) {
  const imageId = PICTURE_FILE.exec((await context.params).file)?.[1];
  if (!imageId) return new Response(null, { status: 404 });

  const { response } = await api().GET("/api/v1/media/categories/{image_id}.webp", {
    params: { path: { image_id: imageId } },
    parseAs: "stream",
  });
  if (!response.ok) return new Response(null, { status: 404 });

  return new Response(response.body, {
    headers: { "Content-Type": "image/webp", "Cache-Control": CACHE },
  });
}
