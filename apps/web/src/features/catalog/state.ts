import type { ErrorCode } from "@/lib/api/client";

export type CatalogState = {
  done?: boolean;
  error?: ErrorCode;
  /** Names of the fields that could not be understood. */
  invalid?: string[];
};
