import { Field } from "@base-ui/react/field";
import { CircleAlert } from "lucide-react";
import type { ReactNode } from "react";

/** An icon and a text next to the field: the error never depends on colour alone. */
export function FieldError({ children }: { children: ReactNode }) {
  if (!children) return null;

  return (
    <Field.Error match className="flex items-start gap-1 text-sm text-danger">
      <CircleAlert aria-hidden className="size-4 shrink-0" />
      <span>{children}</span>
    </Field.Error>
  );
}
