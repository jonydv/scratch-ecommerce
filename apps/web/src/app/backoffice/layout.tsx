import type { Metadata } from "next";

export const metadata: Metadata = { robots: { index: false, follow: false } };

export default function BackofficeLayout({ children }: LayoutProps<"/backoffice">) {
  return children;
}
