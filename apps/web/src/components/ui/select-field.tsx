import { Field } from "@base-ui/react/field";
import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";
import { FieldError } from "./field-error";
import { controlClassName, type FieldProps } from "./text-field";

type Option = { value: string; label: string; disabled?: boolean };

type SelectFieldProps = FieldProps &
  Omit<ComponentProps<"select">, "className" | "children"> & {
    options: Option[];
    placeholder?: string;
  };

/** The native select: phones show their own picker, which everyone already knows. */
export function SelectField({
  label,
  description,
  error,
  className,
  name,
  disabled,
  options,
  placeholder,
  defaultValue,
  value,
  ...props
}: SelectFieldProps) {
  return (
    <Field.Root
      name={name}
      disabled={disabled}
      invalid={Boolean(error)}
      className={cn("flex flex-col gap-1", className)}
    >
      <Field.Label className="text-sm font-medium">{label}</Field.Label>
      {description && (
        <Field.Description className="text-sm text-text-muted">{description}</Field.Description>
      )}
      <Field.Control
        className={controlClassName}
        render={
          <select
            {...props}
            value={value}
            defaultValue={value === undefined ? (defaultValue ?? "") : undefined}
          >
            {placeholder && (
              <option value="" disabled>
                {placeholder}
              </option>
            )}
            {options.map((option) => (
              <option key={option.value} value={option.value} disabled={option.disabled}>
                {option.label}
              </option>
            ))}
          </select>
        }
      />
      <FieldError>{error}</FieldError>
    </Field.Root>
  );
}
