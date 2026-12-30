"use client";

import { Upload } from "lucide-react";
import { type ComponentProps, type ReactNode, useId, useState } from "react";
import { cn } from "@/lib/utils";

type FileFieldProps = Omit<ComponentProps<"input">, "type" | "className" | "id"> & {
  label: ReactNode;
  description?: ReactNode;
  className?: string;
};

/**
 * One large area to tap or to drop files on. The native input covers it, so the picker,
 * dropping and the keyboard work as the browser does them.
 */
export function FileField({
  label,
  description,
  className,
  disabled,
  onChange,
  ...props
}: FileFieldProps) {
  const id = useId();
  const [over, setOver] = useState(false);
  const [chosen, setChosen] = useState("");

  return (
    <div
      className={cn(
        "relative flex w-full flex-col items-center gap-2 rounded-md border border-dashed border-control-border bg-surface p-6 text-center has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-focus has-focus-visible:outline-solid",
        over && "border-primary bg-card outline-2 outline-primary outline-solid",
        className,
      )}
    >
      <Upload aria-hidden className="size-indicator text-primary" />
      <label
        htmlFor={id}
        className={cn("font-medium underline", disabled ? "text-text-muted" : "text-primary")}
      >
        {label}
      </label>
      {description && (
        <p id={`${id}-description`} className="text-sm text-text-muted">
          {description}
        </p>
      )}
      <p aria-live="polite" className="text-sm font-semibold break-all">
        {chosen}
      </p>
      <input
        {...props}
        onChange={(event) => {
          const input = event.currentTarget;
          onChange?.(event);
          // Read afterwards: whoever uploads at once empties the input.
          setChosen(Array.from(input.files ?? [], (file) => file.name).join(", "));
        }}
        onDragEnter={() => setOver(!disabled)}
        onDragLeave={() => setOver(false)}
        onDrop={() => setOver(false)}
        id={id}
        type="file"
        disabled={disabled}
        aria-describedby={description ? `${id}-description` : undefined}
        className="absolute inset-0 size-full cursor-pointer opacity-0 disabled:cursor-not-allowed"
      />
    </div>
  );
}
