import { api } from "@/lib/api/client";

const PHOTO_FILE = /^([0-9a-f-]{36})\.webp$/;
const UUID = /^[0-9a-f-]{36}$/;
// A photo is never changed: a new one gets a new address.
const CACHE = "public, max-age=31536000, immutable";

/** The browser talks only to Next.js, so the photos kept by the API pass through here. */
export async function GET(_: Request, context: RouteContext<"/media/products/[productId]/[file]">) {
  const { productId, file } = await context.params;
  const imageId = PHOTO_FILE.exec(file)?.[1];
  if (!imageId || !UUID.test(productId)) return new Response(null, { status: 404 });

  const { response } = await api().GET("/api/v1/media/products/{product_id}/{image_id}.webp", {
    params: { path: { product_id: productId, image_id: imageId } },
    parseAs: "stream",
  });
  if (!response.ok) return new Response(null, { status: 404 });

  return new Response(response.body, {
    headers: { "Content-Type": "image/webp", "Cache-Control": CACHE },
  });
}
