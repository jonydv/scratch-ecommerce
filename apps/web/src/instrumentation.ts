import { parseEnv } from "@/lib/env";

/** Runs once when the server starts, so a bad configuration stops it. */
export function register() {
  if (process.env.NEXT_RUNTIME !== "nodejs") return;

  try {
    parseEnv(process.env);
  } catch (error) {
    // Throwing is not enough: Next.js logs the error and keeps the process running.
    console.error(error instanceof Error ? error.message : error);
    process.exit(1);
  }
}
