import { getTranslations } from "next-intl/server";
import { getDeliveryOptions } from "./data";

/** Where and when the store delivers, taken from what the team loaded. */
export async function HowToBuy() {
  const localities = await getDeliveryOptions();
  if (!localities?.length) return null;
  const t = await getTranslations("home.howToBuy");
  const days = await getTranslations("localities.weekdays");

  return (
    <section
      aria-labelledby="how-to-buy"
      className="flex flex-col gap-4 rounded-lg border border-divider bg-card p-6"
    >
      <h2 id="how-to-buy" className="text-2xl font-bold">
        {t("title")}
      </h2>
      <ol className="grid gap-4 md:grid-cols-3">
        {(["choose", "locality", "receive"] as const).map((step, index) => (
          <li key={step} className="flex gap-3">
            <span
              aria-hidden
              className="flex size-control shrink-0 items-center justify-center rounded-full bg-accent font-display font-bold text-on-accent"
            >
              {index + 1}
            </span>
            <p>{t(step)}</p>
          </li>
        ))}
      </ol>
      <h3 className="text-lg font-bold">{t("days")}</h3>
      <ul className="grid gap-x-6 gap-y-1 sm:grid-cols-2 lg:grid-cols-4">
        {localities.map((locality) => (
          <li key={locality.id}>
            <span className="font-semibold">{locality.name}</span>
            <span className="block text-sm text-text-muted">
              {locality.weekdays.map((day) => days(String(day) as "0")).join(", ")}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
