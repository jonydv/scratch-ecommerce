import "server-only";
import createClient from "openapi-fetch";
import { parseEnv } from "@/lib/env";
import type { components, paths } from "./schema";

export type ErrorCode = components["schemas"]["ErrorCode"];

export const SESSION_HEADER = "x-session-token";

/** Calls the API from the server, with the credential the browser never sees. */
export function api(sessionToken?: string) {
  const env = parseEnv(process.env);
  return createClient<paths>({
    baseUrl: env.API_BASE_URL,
    cache: "no-store",
    headers: {
      Authorization: `Bearer ${env.INTERNAL_API_TOKEN}`,
      ...(sessionToken && { [SESSION_HEADER]: sessionToken }),
    },
  });
}

/** The code of a failed response. Anything unexpected is reported as an internal error. */
export function errorCode(error: unknown): ErrorCode {
  const code = (error as { code?: ErrorCode } | undefined)?.code;
  return code ?? "INTERNAL_ERROR";
}
