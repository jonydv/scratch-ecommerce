import { describe, expect, it } from "vitest";
import { formatPesosInput, parseInteger, parseList, parsePesos } from "./values";

describe("parsePesos", () => {
  it.each([
    ["1500", 150_000],
    ["1.500", 150_000],
    [" 12.345,6 ", 1_234_560],
    ["0,05", 5],
  ])("reads %s", (text, cents) => {
    expect(parsePesos(text)).toBe(cents);
  });

  it.each(["", "1500.50", "1,500", "-3", "0", "abc"])("rejects %s", (text) => {
    expect(parsePesos(text)).toBeUndefined();
  });
});

describe("formatPesosInput", () => {
  it.each([150_000, 1_234_560, 5])("can be read back (%i)", (cents) => {
    expect(parsePesos(formatPesosInput(cents))).toBe(cents);
  });
});

it("reads integers and lists", () => {
  expect(parseInteger("-4")).toBe(-4);
  expect(parseInteger("1,5")).toBeUndefined();
  expect(parseList(" S, M ,,L")).toEqual(["S", "M", "L"]);
});
