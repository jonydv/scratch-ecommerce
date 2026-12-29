import { Field } from "@base-ui/react/field";
import { Fieldset } from "@base-ui/react/fieldset";
import { Radio } from "@base-ui/react/radio";
import { RadioGroup as BaseRadioGroup } from "@base-ui/react/radio-group";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { FieldError } from "./field-error";

type Option = { value: string; label: ReactNode; disabled?: boolean };

type RadioGroupProps = Omit<BaseRadioGroup.Props<string>, "className" | "children"> & {
  legend: ReactNode;
  options: Option[];
  error?: ReactNode;
  className?: string;
};

export function RadioGroup({
  legend,
  options,
  error,
  className,
  name,
  disabled,
  ...props
}: RadioGroupProps) {
  return (
    <Field.Root
      name={name}
      disabled={disabled}
      invalid={Boolean(error)}
      className={cn("flex flex-col gap-1", className)}
    >
      <Fieldset.Root render={<BaseRadioGroup {...props} />} className="flex flex-col">
        <Fieldset.Legend className="text-sm font-medium">{legend}</Fieldset.Legend>
        {options.map((option) => (
          <Field.Item key={option.value} disabled={option.disabled}>
            <Field.Label className="flex min-h-control cursor-pointer items-center gap-3 data-disabled:cursor-not-allowed data-disabled:opacity-50">
              <Radio.Root
                value={option.value}
                className="flex size-indicator shrink-0 items-center justify-center rounded-full border border-control-border bg-background data-checked:border-primary data-invalid:border-danger"
              >
                <Radio.Indicator className="size-3 rounded-full bg-primary" />
              </Radio.Root>
              {option.label}
            </Field.Label>
          </Field.Item>
        ))}
      </Fieldset.Root>
      <FieldError>{error}</FieldError>
    </Field.Root>
  );
}
