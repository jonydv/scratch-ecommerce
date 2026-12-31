import { getTranslations } from "next-intl/server";
import { buttonVariants } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-field";
import { formatPrice } from "@/components/ui/price";
import { formatDay } from "@/features/orders/format";
import { setLocalityAction } from "./actions";
import { getDeliveryOptions } from "./data";
import { chosenLocality } from "./locality";
import { formatWeekdays } from "./weekdays";

type Props = { slug: string; variantId: string; changed: boolean };

/** When and for how much this would arrive, before adding it to the cart. */
export async function DeliveryBox({ slug, variantId, changed }: Props) {
  const options = await getDeliveryOptions();
  if (!options?.length) return null;
  const chosen = await chosenLocality(options);
  const t = await getTranslations("store.delivery");

  const form = (
    <form action={setLocalityAction} className="flex items-end gap-2">
      <input type="hidden" name="slug" value={slug} />
      <input type="hidden" name="variantId" value={variantId} />
      <NativeSelect
        key={chosen?.id}
        label={t("locality")}
        name="localityId"
        defaultValue={chosen?.id ?? ""}
        required
        options={[
          { value: "", label: t("choose") },
          ...options.map((option) => ({ value: option.id, label: option.name })),
        ]}
      />
      <button type="submit" className={buttonVariants({ variant: "secondary" })}>
        {t("save")}
      </button>
    </form>
  );

  return (
    <section
      aria-labelledby="delivery"
      className="flex flex-col gap-2 rounded-lg border border-divider bg-card p-4"
    >
      <h2 id="delivery" className="font-semibold">
        {chosen ? t("title", { locality: chosen.name }) : t("unknownTitle")}
      </h2>
      {changed && chosen && <p role="status">{t("changed", { locality: chosen.name })}</p>}
      {chosen ? (
        <>
          <p>{t("weekdays", { days: formatWeekdays(chosen.weekdays) })}</p>
          {chosen.next_date && <p>{t("nextDate", { date: formatDay(chosen.next_date) })}</p>}
          <p>
            {chosen.fee_cents === null
              ? t("feePending")
              : t("fee", { amount: formatPrice(chosen.fee_cents) })}
            {chosen.free_from_cents !== null &&
              ` ${t("freeFrom", { amount: formatPrice(chosen.free_from_cents) })}`}
          </p>
          <details>
            <summary className="min-h-control cursor-pointer py-3 font-medium">
              {t("change")}
            </summary>
            {form}
          </details>
        </>
      ) : (
        form
      )}
    </section>
  );
}
