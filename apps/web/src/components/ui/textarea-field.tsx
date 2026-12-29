import { Field } from "@base-ui/react/field";
import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";
import { FieldError } from "./field-error";
import { controlClassName, type FieldProps } from "./text-field";

type TextareaFieldProps = FieldProps & Omit<ComponentProps<"textarea">, "className">;

export function TextareaField({
  label,
  description,
  error,
  className,
  name,
  disabled,
  defaultValue,
  rows = 4,
  ...props
}: TextareaFieldProps) {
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
        className={cn(controlClassName, "py-2")}
        render={<textarea {...props} rows={rows} defaultValue={defaultValue} />}
      />
      <FieldError>{error}</FieldError>
    </Field.Root>
  );
}
