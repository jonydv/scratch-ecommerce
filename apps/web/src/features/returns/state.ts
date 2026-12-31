import type { ErrorCode } from "@/lib/api/client";

export type ReturnState = {
  /** The procedure that was opened. */
  number?: string;
  error?: ErrorCode;
};
