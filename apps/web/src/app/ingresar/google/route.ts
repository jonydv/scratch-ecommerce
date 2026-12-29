import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { GOOGLE_COOKIE_OPTIONS, GOOGLE_STATE_COOKIE } from "@/features/auth/google-cookies";
import { ROUTES } from "@/features/auth/routes";
import { api } from "@/lib/api/client";
import { parseEnv } from "@/lib/env";

/** Sends the person to Google, keeping what is needed to check the answer. */
export async function GET() {
  // Reading cookies first marks this route as one that runs on each request.
  const store = await cookies();
  const { data } = await api().POST("/api/v1/auth/google/authorizations");
  if (!data) redirect(`${ROUTES.login}?error=google`);

  const { url, ...secrets } = data;
  store.set(GOOGLE_STATE_COOKIE, JSON.stringify(secrets), {
    ...GOOGLE_COOKIE_OPTIONS,
    secure: parseEnv(process.env).APP_ENV !== "local",
  });
  redirect(url);
}
