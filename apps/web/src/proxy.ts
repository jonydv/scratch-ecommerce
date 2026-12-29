import { type NextRequest, NextResponse } from "next/server";
import { parseEnv } from "@/lib/env";
import { hasSitePassword } from "@/lib/site-access";

/**
 * Closes the test environment: it asks for a password and keeps out of search engines
 * (docs/plan/12-testing-and-deployment.md). Without SITE_ACCESS_PASSWORD it does nothing.
 */
export function proxy(request: NextRequest) {
  const password = parseEnv(process.env).SITE_ACCESS_PASSWORD;
  if (!password) return NextResponse.next();

  const response = hasSitePassword(request.headers.get("authorization"), password)
    ? NextResponse.next()
    : new NextResponse(null, {
        status: 401,
        headers: { "WWW-Authenticate": 'Basic realm="test", charset="UTF-8"' },
      });
  response.headers.set("X-Robots-Tag", "noindex, nofollow");
  return response;
}
