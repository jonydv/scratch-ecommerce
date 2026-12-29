import "server-only";
import { cookies } from "next/headers";
import { parseEnv } from "@/lib/env";

const SESSION_COOKIE = "session";
/** The backoffice has its own, so the two never mix. */
export const STAFF_COOKIE = "staff_session";

export async function readSessionToken(cookie = SESSION_COOKIE): Promise<string | undefined> {
  return (await cookies()).get(cookie)?.value;
}

/** Only server actions can call this: cookies cannot be set while rendering. */
export async function saveSession(
  session: { token: string; expires_at: string },
  cookie = SESSION_COOKIE,
): Promise<void> {
  (await cookies()).set(cookie, session.token, {
    httpOnly: true,
    // Local development runs without HTTPS.
    secure: parseEnv(process.env).APP_ENV !== "local",
    sameSite: "lax",
    path: "/",
    expires: new Date(session.expires_at),
  });
}

export async function clearSession(cookie = SESSION_COOKIE): Promise<void> {
  (await cookies()).delete(cookie);
}
