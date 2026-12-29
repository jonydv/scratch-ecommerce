import { describe, expect, it } from "vitest";
import { parseEnv } from "./env";

const valid = {
  APP_ENV: "local",
  NEXT_PUBLIC_SITE_URL: "http://localhost:3000",
  API_BASE_URL: "http://localhost:8100",
  INTERNAL_API_TOKEN: "x".repeat(32),
};

describe("parseEnv", () => {
  it("accepts a complete environment", () => {
    expect(parseEnv(valid)).toEqual(valid);
  });

  it("names every missing variable", () => {
    expect(() => parseEnv({})).toThrow(Object.keys(valid).join(", "));
  });

  it("rejects a value outside the allowed list without echoing it", () => {
    const parse = () => parseEnv({ ...valid, APP_ENV: "secret-value" });

    expect(parse).toThrow("APP_ENV");
    expect(parse).not.toThrow("secret-value");
  });
});
