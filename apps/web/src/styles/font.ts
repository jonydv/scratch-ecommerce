import { Figtree } from "next/font/google";
import localFont from "next/font/local";

// Both are served by the store.
const body = Figtree({ subsets: ["latin"], variable: "--font-body" });

/**
 * One cut of Bricolage Grotesque: extra bold, drawn for large sizes. The variable file
 * with that optical size would not fit the font budget. Licence in fonts/OFL.txt.
 */
const headings = localFont({
  src: "./fonts/bricolage-grotesque-800.woff2",
  weight: "800",
  variable: "--font-headings",
});

/** Put on the root element. */
export const fontClassNames = [body.variable, headings.variable];
