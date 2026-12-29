import type messages from "@/messages/es-AR.json";
import type { LOCALE } from "@/i18n/config";

declare module "next-intl" {
  interface AppConfig {
    Locale: typeof LOCALE;
    Messages: typeof messages;
  }
}
