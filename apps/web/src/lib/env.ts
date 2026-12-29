import { z } from "zod";

export const APP_ENVS = ["local", "review", "staging", "production"] as const;
const MIN_SECRET_LENGTH = 32;

const httpUrl = z.url({ protocol: /^https?$/ });

const envSchema = z.object({
  APP_ENV: z.enum(APP_ENVS),
  NEXT_PUBLIC_SITE_URL: httpUrl,
  API_BASE_URL: httpUrl,
  INTERNAL_API_TOKEN: z.string().min(MIN_SECRET_LENGTH),
});

export type Env = z.infer<typeof envSchema>;

/** Throws an error that names the missing or invalid variables, never their values. */
export function parseEnv(source: Record<string, string | undefined>): Env {
  const result = envSchema.safeParse(source);
  if (!result.success) {
    const names = result.error.issues.map((issue) => issue.path.join(".")).join(", ");
    throw new Error(`Invalid environment variables: ${names}`);
  }
  return result.data;
}
