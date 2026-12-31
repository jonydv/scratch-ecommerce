import { describe, expect, it } from "vitest";
import { formatWeekdays } from "./weekdays";

describe("formatWeekdays", () => {
  it("names the days from Monday, in order", () => {
    expect(formatWeekdays([4, 0, 2])).toBe("lunes, miércoles y viernes");
  });

  it("names a single day", () => {
    expect(formatWeekdays([6])).toBe("domingo");
  });
});
