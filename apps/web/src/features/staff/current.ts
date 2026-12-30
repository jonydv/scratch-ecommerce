import "server-only";
import { redirect } from "next/navigation";
import { cache } from "react";
import { readSessionToken, STAFF_COOKIE } from "@/features/auth/session";
import { api } from "@/lib/api/client";
import { STAFF_ROUTES } from "./routes";

/** The signed-in staff member, or the sign-in page. The API checks each call again. */
export const requireStaff = cache(async () => {
  const token = await readSessionToken(STAFF_COOKIE);
  if (!token) redirect(STAFF_ROUTES.signIn);

  const client = api(token);
  const { data } = await client.GET("/api/v1/staff/me");
  if (!data) redirect(STAFF_ROUTES.signIn);
  return { staff: data, client };
});
