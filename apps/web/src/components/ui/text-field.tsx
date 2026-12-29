import { Field } from "@base-ui/react/field";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { FieldError } from "./field-error";

export const controlClassName =
  "min-h-control w-full rounded-md border border-control-border bg-background px-3 text-base text-text data-disabled:cursor-not-allowed data-disabled:bg-surface data-disabled:text-text-muted data-invalid:border-danger";

export type FieldProps = {
  label: ReactNode;
  description?: ReactNode;
  /** Says what happened and how to fix it. */
  error?: ReactNode;
  className?: string;
};

type TextFieldProps = FieldProps & Omit<Field.Control.Props, "className">;

export function TextField({
  label,
  description,
  error,
  className,
  name,
  disabled,
  ...props
}: TextFieldProps) {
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
      <Field.Control className={controlClassName} {...props} />
      <FieldError>{error}</FieldError>
    </Field.Root>
  );
}
