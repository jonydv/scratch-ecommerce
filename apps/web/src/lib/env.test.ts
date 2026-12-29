import { describe, expect, it } from "vitest";
import { parseEnv } from "./env";

const valid = { APP_ENV: "local", NEXT_PUBLIC_SITE_URL: "http://localhost:3000" };

describe("parseEnv", () => {
  it("accepts a complete environment", () => {
    expect(parseEnv(valid)).toEqual(valid);
  });

  it("names every missing variable", () => {
    expect(() => parseEnv({})).toThrow("APP_ENV, NEXT_PUBLIC_SITE_URL");
  });

  it("rejects a value outside the allowed list without echoing it", () => {
    const parse = () => parseEnv({ ...valid, APP_ENV: "secret-value" });

    expect(parse).toThrow("APP_ENV");
    expect(parse).not.toThrow("secret-value");
  });
});
