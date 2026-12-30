import { describe, expect, it } from "vitest";
import { moved } from "./moved";

const ids = ["a", "b", "c"];

describe("moved", () => {
  it("takes one up", () => {
    expect(moved(ids, "c", "a")).toEqual(["c", "a", "b"]);
  });

  it("takes one down", () => {
    expect(moved(ids, "a", "c")).toEqual(["b", "c", "a"]);
  });

  it("changes nothing without somewhere else to go", () => {
    expect(moved(ids, "a", "a")).toBe(ids);
    expect(moved(ids, "x", "a")).toBe(ids);
  });
});
