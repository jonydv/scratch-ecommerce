import NextLink from "next/link";
import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

/** Underlined, so that it does not rely on colour alone. */
export function TextLink({ className, ...props }: ComponentProps<typeof NextLink>) {
  return (
    <NextLink
      className={cn("rounded-sm text-primary underline hover:text-primary-hover", className)}
      {...props}
    />
  );
}
