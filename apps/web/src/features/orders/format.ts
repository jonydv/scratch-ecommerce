import { LOCALE, STORE_TIME_ZONE } from "@/i18n/config";

// The API sends a calendar date, so it is read and written in the same zone.
const day = new Intl.DateTimeFormat(LOCALE, {
  weekday: "long",
  day: "numeric",
  month: "long",
  timeZone: "UTC",
});

const moment = new Intl.DateTimeFormat(LOCALE, {
  dateStyle: "long",
  timeStyle: "short",
  hourCycle: "h23",
  timeZone: STORE_TIME_ZONE,
});

export const formatDay = (date: string) => day.format(new Date(date));
export const formatMoment = (instant: string) => moment.format(new Date(instant));
