import { describe, expect, it } from "vitest";
import { hasSitePassword } from "./site-access";

const basic = (value: string) => `Basic ${Buffer.from(value).toString("base64")}`;

describe("hasSitePassword", () => {
  it("accepts the password with any user name, colons included", () => {
    expect(hasSitePassword(basic("equipo:clave:con:puntos"), "clave:con:puntos")).toBe(true);
    expect(hasSitePassword(basic(":secreta"), "secreta")).toBe(true);
  });

  it.each([null, "", "Bearer x", "Basic", basic("equipo:otra"), basic("secreta")])(
    "rejects %s",
    (header) => {
      expect(hasSitePassword(header, "secreta")).toBe(false);
    },
  );
});
