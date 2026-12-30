import { useTranslations } from "next-intl";
import { buttonVariants } from "@/components/ui/button";
import { NativeCheckbox, NativeSelect } from "@/components/ui/native-field";
import { FILTER_PARAMS, type Filters, SORTS } from "./filters";

/** A plain form that reloads the list, so it works without JavaScript. */
export function FilterForm({ path, q, filters }: { path: string; q?: string; filters: Filters }) {
  const t = useTranslations("store.filters");

  return (
    <form
      action={path}
      aria-label={t("label")}
      className="flex flex-wrap items-end gap-x-6 gap-y-3 rounded-lg border border-divider bg-card p-4"
    >
      {q && <input type="hidden" name="q" value={q} />}
      <div className="w-full sm:max-w-xs">
        <NativeSelect
          label={t("sort")}
          name={FILTER_PARAMS.sort}
          defaultValue={filters.sort}
          options={SORTS.map((sort) => ({ value: sort, label: t(sort) }))}
        />
      </div>
      <NativeCheckbox
        label={t("onSale")}
        name={FILTER_PARAMS.onSale}
        value="1"
        defaultChecked={filters.onSale}
      />
      <NativeCheckbox
        label={t("inStock")}
        name={FILTER_PARAMS.inStock}
        value="1"
        defaultChecked={filters.inStock}
      />
      <button type="submit" className={buttonVariants({ variant: "secondary" })}>
        {t("apply")}
      </button>
    </form>
  );
}
