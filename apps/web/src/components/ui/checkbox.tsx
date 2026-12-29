import { Checkbox as BaseCheckbox } from "@base-ui/react/checkbox";
import { Field } from "@base-ui/react/field";
import { Check } from "lucide-react";
import { cn } from "@/lib/utils";
import { FieldError } from "./field-error";
import type { FieldProps } from "./text-field";

type CheckboxProps = Omit<FieldProps, "description"> &
  Omit<BaseCheckbox.Root.Props, "className" | "children">;

export function Checkbox({ label, error, className, name, disabled, ...props }: CheckboxProps) {
  return (
    <Field.Root
      name={name}
      disabled={disabled}
      invalid={Boolean(error)}
      className={cn("flex flex-col gap-1", className)}
    >
      {/* The whole row is the touch target. */}
      <Field.Label className="flex min-h-control cursor-pointer items-center gap-3 data-disabled:cursor-not-allowed data-disabled:opacity-50">
        <BaseCheckbox.Root
          className="flex size-indicator shrink-0 items-center justify-center rounded-sm border border-control-border bg-background data-checked:border-primary data-checked:bg-primary data-checked:text-on-primary data-invalid:border-danger"
          {...props}
        >
          <BaseCheckbox.Indicator>
            <Check aria-hidden className="size-4" />
          </BaseCheckbox.Indicator>
        </BaseCheckbox.Root>
        {label}
      </Field.Label>
      <FieldError>{error}</FieldError>
    </Field.Root>
  );
}
