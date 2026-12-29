import type { components } from "@/lib/api/schema";

export type Product = components["schemas"]["ProductOut"];
export type Variant = components["schemas"]["VariantOut"];
export type Category = components["schemas"]["CategoryOut"];

export const MAX_OPTIONS = 3;
export const MAX_UPLOAD_BYTES = 8 * 1024 * 1024;
export const ACCEPTED_IMAGES = "image/jpeg,image/png,image/webp";
export const COLOR_OPTION_NAME = "color";

export const STOCK_REASONS = ["initial", "purchase", "correction", "damage"] as const;
export const MEASURES = ["weight_grams", "length_mm", "width_mm", "height_mm"] as const;

export const STATUS_CHANGES = {
  draft: ["published", "archived"],
  published: ["draft", "archived"],
  archived: ["draft"],
} as const;
