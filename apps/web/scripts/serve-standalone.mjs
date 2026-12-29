/** Serves the production build the same way the Docker image does. Run `pnpm build` first. */

import { cpSync, existsSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const standalone = `${root}.next/standalone`;

const envFile = `${root}../../.env`;
if (existsSync(envFile)) process.loadEnvFile(envFile);
process.env.APP_ENV ??= "local";
process.env.NEXT_PUBLIC_SITE_URL ??= "http://localhost:3100";
// The pages measured here do not call the API.
process.env.API_BASE_URL ??= "http://localhost:8100";
process.env.INTERNAL_API_TOKEN ??= "x".repeat(32);
process.env.PORT = "3100";
process.env.HOSTNAME = "127.0.0.1";

cpSync(`${root}.next/static`, `${standalone}/.next/static`, { recursive: true });
process.chdir(standalone);
await import(pathToFileURL(`${standalone}/server.js`).href);
