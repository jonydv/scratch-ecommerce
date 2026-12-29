import { z } from "zod";

export const APP_ENVS = ["local", "review", "staging", "production"] as const;
const MIN_SECRET_LENGTH = 32;

const httpUrl = z.url({ protocol: /^https?$/ });

// Environments that anyone on the internet can reach, and that are not the store.
const CLOSED_ENVS: readonly string[] = ["review", "staging"];

const baseSchema = z.object({
  APP_ENV: z.enum(APP_ENVS),
  NEXT_PUBLIC_SITE_URL: httpUrl,
  API_BASE_URL: httpUrl,
  INTERNAL_API_TOKEN: z.string().min(MIN_SECRET_LENGTH),
  SITE_ACCESS_PASSWORD: z.string().optional(),
});

const envSchema = baseSchema.refine(
  (env) => !CLOSED_ENVS.includes(env.APP_ENV) || Boolean(env.SITE_ACCESS_PASSWORD),
  { path: ["SITE_ACCESS_PASSWORD"] },
);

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
