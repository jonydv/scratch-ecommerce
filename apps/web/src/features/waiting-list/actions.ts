"use server";

import { redirect } from "next/navigation";
import { text } from "@/features/auth/validation";
import { api } from "@/lib/api/client";
import { WAITING_LIST_RESULTS } from "./results";

/**
 * Answers through the address, so the form needs no script of its own.
 * The email never goes in the address: it is personal data.
 */
export async function joinWaitingListAction(form: FormData): Promise<void> {
  // A field people never see. Programs fill it in, and get the same answer as everyone.
  if (text(form, "website")) redirect(WAITING_LIST_RESULTS.done);

  const { response } = await api().POST("/api/v1/waiting-list", {
    body: { email: text(form, "email").trim(), consent: form.has("consent") as true },
  });
  redirect(response.ok ? WAITING_LIST_RESULTS.done : WAITING_LIST_RESULTS.failed);
}
