/** Runs once when the server starts, so a bad configuration stops it. */
export async function register() {
  // Node-only code stays in its own file, out of the edge bundle.
  if (process.env.NEXT_RUNTIME === "nodejs") {
    const { stopOnInvalidEnv } = await import("./instrumentation-node");
    stopOnInvalidEnv();
  }
}
