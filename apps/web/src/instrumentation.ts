import { parseEnv } from "@/lib/env";

/** Runs once before the server accepts requests, so a bad configuration stops it. */
export function register() {
  parseEnv(process.env);
}
