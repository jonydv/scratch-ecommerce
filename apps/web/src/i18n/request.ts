import { getRequestConfig } from "next-intl/server";
import messages from "@/messages/es-AR.json";
import { LOCALE, TIME_ZONE } from "./config";

export default getRequestConfig(async () => ({
  locale: LOCALE,
  timeZone: TIME_ZONE,
  messages,
}));
