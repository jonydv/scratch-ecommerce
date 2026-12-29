import { Dialog as BaseDialog } from "@base-ui/react/dialog";
import { X } from "lucide-react";
import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { buttonVariants } from "./button";

export const Dialog = BaseDialog.Root;
export const DialogTrigger = BaseDialog.Trigger;
export const DialogClose = BaseDialog.Close;

type DialogContentProps = {
  title: ReactNode;
  description?: ReactNode;
  children?: ReactNode;
};

/** Traps the focus, closes with Escape and returns the focus to the trigger. */
export function DialogContent({ title, description, children }: DialogContentProps) {
  const t = useTranslations("ui");

  return (
    <BaseDialog.Portal>
      <BaseDialog.Backdrop className="fixed inset-0 bg-backdrop transition-opacity data-ending-style:opacity-0 data-starting-style:opacity-0" />
      <BaseDialog.Viewport className="fixed inset-0 flex items-center justify-center p-4">
        <BaseDialog.Popup className="flex max-h-full w-full max-w-md flex-col gap-4 overflow-y-auto rounded-lg bg-background p-6 shadow-window transition-opacity data-ending-style:opacity-0 data-starting-style:opacity-0">
          <div className="flex items-start justify-between gap-4">
            <BaseDialog.Title className="text-xl font-semibold">{title}</BaseDialog.Title>
            <BaseDialog.Close
              aria-label={t("close")}
              className={buttonVariants({ variant: "ghost" })}
            >
              <X aria-hidden className="size-indicator" />
            </BaseDialog.Close>
          </div>
          {description && (
            <BaseDialog.Description className="text-text-muted">
              {description}
            </BaseDialog.Description>
          )}
          {children}
        </BaseDialog.Popup>
      </BaseDialog.Viewport>
    </BaseDialog.Portal>
  );
}
