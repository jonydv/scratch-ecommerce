import { describe, expect, it } from "vitest";
import { daysSince } from "./age";

describe("daysSince", () => {
  it("counts the store's calendar days, not periods of 24 hours", () => {
    // 23:30 and 00:30 in Argentina.
    const then = "2026-03-01T02:30:00Z";
    expect(daysSince(then, new Date("2026-03-01T02:59:00Z"))).toBe(0);
    expect(daysSince(then, new Date("2026-03-01T03:30:00Z"))).toBe(1);
  });
});
