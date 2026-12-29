import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

const VARIANTS = {
  info: { Icon: Info, accent: "text-primary", role: "status" },
  success: { Icon: CircleCheck, accent: "text-success", role: "status" },
  warning: { Icon: TriangleAlert, accent: "text-warning", role: "status" },
  // Interrupts the screen reader, so it is reserved for errors.
  danger: { Icon: CircleAlert, accent: "text-danger", role: "alert" },
} as const;

type AlertProps = {
  variant?: keyof typeof VARIANTS;
  title: ReactNode;
  children?: ReactNode;
  className?: string;
};

export function Alert({ variant = "info", title, children, className }: AlertProps) {
  const { Icon, accent, role } = VARIANTS[variant];

  return (
    <div
      role={role}
      className={cn("flex gap-3 rounded-md border border-divider bg-surface p-4", className)}
    >
      <Icon aria-hidden className={cn("size-indicator shrink-0", accent)} />
      <div className="flex flex-col gap-1">
        <p className="font-semibold">{title}</p>
        {children && <div className="text-text-muted">{children}</div>}
      </div>
    </div>
  );
}
