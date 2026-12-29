import { Geist } from "next/font/google";

/** One variable family, downloaded at build time and served by the store. */
export const font = Geist({ subsets: ["latin"], variable: "--font-geist" });
