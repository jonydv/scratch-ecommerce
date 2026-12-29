import { describe, expect, it } from "vitest";
import { isPasswordError } from "./form-state";
import { invalidFields } from "./validation";

function form(values: Record<string, string>): FormData {
  const data = new FormData();
  Object.entries(values).forEach(([name, value]) => data.set(name, value));
  return data;
}

describe("invalidFields", () => {
  it("accepts a complete form", () => {
    const data = form({ fullName: "Ana", email: "ana@example.com", password: "x" });

    expect(invalidFields(data, ["fullName", "email", "password"])).toBeUndefined();
  });

  it("marks each empty or malformed field", () => {
    const data = form({ fullName: "   ", email: "ana", password: "" });

    expect(invalidFields(data, ["fullName", "email", "password"])).toEqual({
      fullName: true,
      email: true,
      password: true,
    });
  });
});

describe("isPasswordError", () => {
  it("tells password problems from the rest", () => {
    expect(isPasswordError("PASSWORD_BREACHED")).toBe(true);
    expect(isPasswordError("INVALID_CREDENTIALS")).toBe(false);
    expect(isPasswordError(undefined)).toBe(false);
  });
});
