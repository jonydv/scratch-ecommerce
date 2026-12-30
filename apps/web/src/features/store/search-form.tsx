import { useTranslations } from "next-intl";
import { buttonVariants } from "@/components/ui/button";
import { NativeTextField } from "@/components/ui/native-field";
import { STORE_ROUTES } from "./routes";

/** A plain form that goes to the results, so it works without JavaScript. */
export function SearchForm({ text }: { text?: string }) {
  const t = useTranslations("store");

  return (
    <form action={STORE_ROUTES.products} role="search" className="flex items-end gap-2">
      <NativeTextField label={t("search")} name="q" type="search" defaultValue={text} />
      <button type="submit" className={buttonVariants({ variant: "secondary" })}>
        {t("searchSubmit")}
      </button>
    </form>
  );
}
