/** Automatic controls of the design system: token contrast, and no raw values elsewhere. */

import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const SRC_DIR = fileURLToPath(new URL("..", import.meta.url));
const tokens = readFileSync(join(SRC_DIR, "styles", "tokens.css"), "utf8");

const TEXT_CONTRAST = 4.5;
const CONTROL_CONTRAST = 3;

function declarations(pattern: RegExp): Map<string, string> {
  return new Map([...tokens.matchAll(pattern)].map((match) => [match[1], match[2]]));
}

const baseColours = declarations(/--([a-z]+(?:-[a-z0-9]+)*):\s*(#[0-9a-f]{6});/g);
// Each colour with a meaning is light-dark(light, dark).
const meanings = [
  ...tokens.matchAll(
    /--color-([a-z-]+):\s*light-dark\(var\(--([a-z0-9-]+)\), var\(--([a-z0-9-]+)\)\);/g,
  ),
];
const THEMES = { light: 2, dark: 3 } as const;
type Theme = keyof typeof THEMES;

function hexOf(name: string, theme: Theme): string {
  const meaning = meanings.find((match) => match[1] === name);
  const hex = baseColours.get(meaning?.[THEMES[theme]] ?? "");
  if (!hex) throw new Error(`Unknown colour token: ${name}`);
  return hex;
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((start) => {
    const channel = parseInt(hex.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(first: string, second: string, theme: Theme): number {
  const [light, dark] = [first, second]
    .map((name) => luminance(hexOf(name, theme)))
    .sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

const TEXT_COLOURS = [
  "text",
  "text-muted",
  "primary",
  "primary-hover",
  "sale",
  "danger",
  "success",
  "warning",
];

describe.each(Object.keys(THEMES) as Theme[])("token contrast, %s theme", (theme) => {
  const textPairs = [
    ...TEXT_COLOURS.flatMap((colour) => [
      [colour, "background"],
      [colour, "card"],
      [colour, "surface"],
    ]),
    ["on-primary", "primary"],
    ["on-primary", "primary-hover"],
    ["on-accent", "accent"],
    ["on-hero", "hero"],
    ["on-danger", "danger"],
  ];

  it.each(textPairs)("%s on %s is readable as text", (colour, on) => {
    expect(contrast(colour, on, theme)).toBeGreaterThanOrEqual(TEXT_CONTRAST);
  });

  it.each(
    ["focus", "control-border"].flatMap((colour) =>
      ["background", "card", "surface"].map((on) => [colour, on]),
    ),
  )("%s on %s is visible as a control", (colour, on) => {
    expect(contrast(colour, on, theme)).toBeGreaterThanOrEqual(CONTROL_CONTRAST);
  });
});

const SPACING_PREFIXES = "p|px|py|pt|pr|pb|pl|m|mx|my|mt|mr|mb|ml|gap|gap-x|gap-y|h|w|size|min-h";
const ALLOWED_STEPS = new Set(["0", "1", "2", "3", "4", "6", "8", "12", "16"]);

const FORBIDDEN: [string, RegExp][] = [
  ["a raw colour", /#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch)\(/g],
  // Arbitrary variants such as has-[…]: are allowed; arbitrary values such as w-[13px] are not.
  ["an arbitrary value", /(?<=[a-z])-\[[^\]\s]*\](?![:/\]])/g],
  [
    "a base token",
    /var\(--(?:white|ink|lime|paper|sand|stone|moss|night|cream|sage|berry|red|emerald|amber|blue)\b/g,
  ],
];

function offScaleSpacing(source: string): string[] {
  const utility = new RegExp(`(?<![\\w-])-?(?:${SPACING_PREFIXES})-(\\d+(?:\\.\\d+)?)\\b`, "g");
  return [...source.matchAll(utility)]
    .filter((match) => !ALLOWED_STEPS.has(match[1]))
    .map((match) => match[0]);
}

function violations(source: string): string[] {
  const raw = FORBIDDEN.flatMap(([what, pattern]) =>
    [...source.matchAll(pattern)].map((match) => `${what}: ${match[0]}`),
  );
  return [...raw, ...offScaleSpacing(source).map((found) => `spacing off the scale: ${found}`)];
}

describe("no raw values outside the tokens", () => {
  const files = readdirSync(SRC_DIR, { recursive: true, encoding: "utf8" })
    .map((file) => join(SRC_DIR, file))
    .filter((file) => /\.(tsx?|css)$/.test(file))
    .filter((file) => !file.endsWith("tokens.css") && !/\.test\.tsx?$/.test(file));

  it.each(files.map((file) => [relative(SRC_DIR, file), file]))("%s", (_, file) => {
    expect(violations(readFileSync(file, "utf8"))).toEqual([]);
  });

  it.each(["#fff", "w-[13px]", "p-5", "mt-10", "var(--lime)"])("rejects %s", (sample) => {
    expect(violations(`className="${sample}"`)).not.toEqual([]);
  });

  it.each(["p-4 gap-2 h-control", "has-[svg]:px-3", "data-[disabled]:opacity-50"])(
    "accepts %s",
    (sample) => {
      expect(violations(`className="${sample}"`)).toEqual([]);
    },
  );
});
