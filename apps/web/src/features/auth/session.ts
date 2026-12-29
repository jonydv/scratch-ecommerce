import "server-only";
import { cookies } from "next/headers";
import { parseEnv } from "@/lib/env";

const SESSION_COOKIE = "session";

export async function readSessionToken(): Promise<string | undefined> {
  return (await cookies()).get(SESSION_COOKIE)?.value;
}

/** Only server actions can call this: cookies cannot be set while rendering. */
export async function saveSession(session: { token: string; expires_at: string }): Promise<void> {
  (await cookies()).set(SESSION_COOKIE, session.token, {
    httpOnly: true,
    // Local development runs without HTTPS.
    secure: parseEnv(process.env).APP_ENV !== "local",
    sameSite: "lax",
    path: "/",
    expires: new Date(session.expires_at),
  });
}

export async function clearSession(): Promise<void> {
  (await cookies()).delete(SESSION_COOKIE);
}
