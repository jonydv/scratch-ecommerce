import { Button as BaseButton } from "@base-ui/react/button";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
import { Spinner } from "./spinner";

export const buttonVariants = cva(
  "inline-flex min-h-control min-w-control cursor-pointer items-center justify-center gap-2 rounded-md border px-4 text-base font-medium transition-colors select-none active:shadow-card data-disabled:cursor-not-allowed data-disabled:opacity-50",
  {
    variants: {
      variant: {
        primary: "border-primary bg-primary text-on-primary hover:bg-primary-hover",
        secondary: "border-control-border bg-background text-primary hover:bg-surface",
        danger: "border-danger bg-danger text-on-primary",
        ghost: "border-transparent text-primary hover:bg-surface",
      },
    },
    defaultVariants: { variant: "primary" },
  },
);

type ButtonProps = Omit<BaseButton.Props, "className"> &
  VariantProps<typeof buttonVariants> & { className?: string; loading?: boolean };

export function Button({
  className,
  variant,
  loading = false,
  disabled,
  children,
  ...props
}: ButtonProps) {
  return (
    <BaseButton
      className={cn(buttonVariants({ variant }), className)}
      disabled={disabled || loading}
      // A button that starts loading must not lose the keyboard focus.
      focusableWhenDisabled={loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading && <Spinner />}
      {children}
    </BaseButton>
  );
}
