import { LOCALE, STORE_TIME_ZONE } from "@/i18n/config";

const calendarDay = new Intl.DateTimeFormat(LOCALE, {
  year: "numeric",
  month: "numeric",
  day: "numeric",
  timeZone: STORE_TIME_ZONE,
});

/** Midnight of the store's calendar day of an instant, as a number to subtract. */
function dayOf(instant: Date): number {
  const parts = Object.fromEntries(
    calendarDay.formatToParts(instant).map((part) => [part.type, Number(part.value)]),
  );
  return Date.UTC(parts.year, parts.month - 1, parts.day);
}

/** Calendar days of the store between then and now. */
export function daysSince(instant: string, now = new Date()): number {
  return Math.round((dayOf(now) - dayOf(new Date(instant))) / 86_400_000);
}
