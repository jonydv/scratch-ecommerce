import { LOCALE } from "@/i18n/config";

const name = new Intl.DateTimeFormat(LOCALE, { weekday: "long", timeZone: "UTC" });
const list = new Intl.ListFormat(LOCALE, { type: "conjunction" });

/** The API counts from Monday as 0, and 1 January 2024 was a Monday. */
export function formatWeekdays(weekdays: number[]): string {
  return list.format(
    [...weekdays].sort().map((day) => name.format(new Date(Date.UTC(2024, 0, 1 + day)))),
  );
}
