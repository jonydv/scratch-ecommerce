import { parseEnv } from "@/lib/env";

/** Throwing is not enough: Next.js logs the error and keeps the process running. */
export function stopOnInvalidEnv() {
  try {
    parseEnv(process.env);
  } catch (error) {
    console.error(error instanceof Error ? error.message : error);
    process.exit(1);
  }
}
