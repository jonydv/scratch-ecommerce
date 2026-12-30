"use client";

import NextLink from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

/** Only the mark of the current page needs the browser. */
export function TabLink({ href, children }: { href: string; children: ReactNode }) {
  const current = usePathname() === href;

  return (
    <NextLink
      href={href}
      prefetch={false}
      aria-current={current ? "page" : undefined}
      className="group flex flex-col items-center justify-center gap-1 text-sm text-text-muted aria-[current=page]:font-semibold aria-[current=page]:text-text"
    >
      {children}
    </NextLink>
  );
}
