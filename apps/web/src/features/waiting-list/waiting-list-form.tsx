import { useTranslations } from "next-intl";
import { Alert } from "@/components/ui/alert";
import { buttonVariants } from "@/components/ui/button";
import { NativeCheckbox, NativeTextField } from "@/components/ui/native-field";
import { joinWaitingListAction } from "./actions";
import { RESULT } from "./results";

export function WaitingListForm({ result }: { result?: string }) {
  const t = useTranslations("home.waitingList");

  if (result === RESULT.done) return <Alert variant="success" title={t("done")} />;

  return (
    <form action={joinWaitingListAction} className="flex flex-col items-start gap-4">
      {result === RESULT.failed && <Alert variant="danger" title={t("failed")} />}
      <NativeTextField label={t("email")} name="email" type="email" autoComplete="email" required />
      <NativeCheckbox name="consent" label={t("consent")} required />
      <input type="text" name="website" tabIndex={-1} autoComplete="off" aria-hidden hidden />
      <button type="submit" className={buttonVariants()}>
        {t("submit")}
      </button>
      <p className="text-sm text-text-muted">{t("privacy")}</p>
    </form>
  );
}
