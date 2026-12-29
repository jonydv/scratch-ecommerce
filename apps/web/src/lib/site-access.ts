import { timingSafeEqual } from "node:crypto";

/** True when an `Authorization: Basic` header carries the password. Any user name works. */
export function hasSitePassword(header: string | null, password: string): boolean {
  const [scheme, encoded] = (header ?? "").split(" ");
  if (scheme !== "Basic" || !encoded) return false;
  const decoded = Buffer.from(encoded, "base64").toString("utf-8");
  const given = Buffer.from(decoded.slice(decoded.indexOf(":") + 1));
  const expected = Buffer.from(password);
  return (
    decoded.includes(":") && given.length === expected.length && timingSafeEqual(given, expected)
  );
}
