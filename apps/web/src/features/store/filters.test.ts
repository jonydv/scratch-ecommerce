import { describe, expect, it } from "vitest";
import { filterParams, parseFilters } from "./filters";

describe("catalogue filters in the address", () => {
  it("ignores an order it does not know", () => {
    expect(parseFilters({ orden: "cheapest" }).sort).toBe("newest");
  });

  it("writes back only what was chosen", () => {
    const filters = parseFilters({ orden: "price_asc", stock: "1" });

    expect(filterParams(filters)).toEqual({ orden: "price_asc", stock: "1" });
    expect(filterParams(parseFilters({}))).toEqual({});
  });
});
