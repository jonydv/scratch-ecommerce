/**
 * Fields made only of HTML: they add no JavaScript, for the pages where weight matters.
 * The browser validates them with its own messages.
 */

import { type ComponentProps, type ReactNode, useId } from "react";
import { controlClassName } from "./text-field";

type Props = Omit<ComponentProps<"input">, "className" | "id"> & { label: ReactNode };

export function NativeTextField({ label, ...props }: Props) {
  const id = useId();

  return (
    <div className="flex w-full flex-col gap-1">
      <label htmlFor={id} className="text-sm font-medium">
        {label}
      </label>
      <input {...props} id={id} className={controlClassName} />
    </div>
  );
}

type SelectProps = Omit<ComponentProps<"select">, "className" | "id"> & {
  label: ReactNode;
  options: { value: string; label: string }[];
};

export function NativeSelect({ label, options, ...props }: SelectProps) {
  const id = useId();

  return (
    <div className="flex w-full flex-col gap-1">
      <label htmlFor={id} className="text-sm font-medium">
        {label}
      </label>
      <select {...props} id={id} className={controlClassName}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  );
}

export function NativeCheckbox({ label, ...props }: Omit<Props, "type">) {
  return (
    // The whole row is the touch target.
    <label className="flex min-h-control cursor-pointer items-center gap-3">
      <input {...props} type="checkbox" className="size-indicator shrink-0 accent-primary" />
      {label}
    </label>
  );
}
