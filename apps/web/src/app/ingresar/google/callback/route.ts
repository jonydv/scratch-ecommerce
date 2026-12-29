import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { NextRequest } from "next/server";
import { z } from "zod";
import {
  GOOGLE_COOKIE_OPTIONS,
  GOOGLE_LINK_COOKIE,
  GOOGLE_STATE_COOKIE,
} from "@/features/auth/google-cookies";
import { ROUTES } from "@/features/auth/routes";
import { saveSession } from "@/features/auth/session";
import { api } from "@/lib/api/client";
import { parseEnv } from "@/lib/env";

const saved = z.object({ state: z.string(), nonce: z.string(), code_verifier: z.string() });

function parse(value: string | undefined) {
  try {
    return saved.safeParse(JSON.parse(value ?? "")).data;
  } catch {
    return undefined;
  }
}

export async function GET(request: NextRequest) {
  const store = await cookies();
  const expected = parse(store.get(GOOGLE_STATE_COOKIE)?.value);
  store.delete({ name: GOOGLE_STATE_COOKIE, path: GOOGLE_COOKIE_OPTIONS.path });

  const code = request.nextUrl.searchParams.get("code");
  const state = request.nextUrl.searchParams.get("state");
  // A state that does not match means this browser did not start the sign-in.
  if (!code || !expected || state !== expected.state) redirect(`${ROUTES.login}?error=google`);

  const { data } = await api().POST("/api/v1/auth/google/sessions", {
    body: { code, nonce: expected.nonce, code_verifier: expected.code_verifier },
  });
  if (data?.session) {
    await saveSession(data.session);
    redirect(ROUTES.account);
  }
  if (data?.link_token) {
    store.set(GOOGLE_LINK_COOKIE, data.link_token, {
      ...GOOGLE_COOKIE_OPTIONS,
      secure: parseEnv(process.env).APP_ENV !== "local",
    });
    redirect(ROUTES.linkGoogle);
  }
  redirect(`${ROUTES.login}?error=google`);
}
