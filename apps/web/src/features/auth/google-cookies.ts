/** Short-lived, and only sent to the pages of the Google sign-in. */
export const GOOGLE_STATE_COOKIE = "google_sign_in";
export const GOOGLE_LINK_COOKIE = "google_link";

export const GOOGLE_COOKIE_OPTIONS = {
  httpOnly: true,
  // Lax, so that it survives the redirect back from Google.
  sameSite: "lax",
  path: "/ingresar/google",
  maxAge: 10 * 60,
} as const;
