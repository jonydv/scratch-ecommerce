import { Tabs as BaseTabs } from "@base-ui/react/tabs";
import { cn } from "@/lib/utils";

export const Tabs = BaseTabs.Root;

type ListProps = Omit<BaseTabs.List.Props, "className"> & {
  className?: string;
  /** What the group of tabs is about, for screen readers. */
  "aria-label": string;
};

export function TabsList({ className, ...props }: ListProps) {
  return (
    <BaseTabs.List
      className={cn("flex gap-1 overflow-x-auto border-b border-divider p-1", className)}
      {...props}
    />
  );
}

export function TabsTab({
  className,
  ...props
}: Omit<BaseTabs.Tab.Props, "className"> & { className?: string }) {
  return (
    <BaseTabs.Tab
      className={cn(
        // The line and the weight mark the active tab, not only the colour.
        "min-h-control cursor-pointer border-b-2 border-transparent px-3 whitespace-nowrap text-text-muted hover:text-text data-active:border-primary data-active:font-semibold data-active:text-text data-disabled:cursor-not-allowed data-disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}

export function TabsPanel({
  className,
  ...props
}: Omit<BaseTabs.Panel.Props, "className"> & { className?: string }) {
  return <BaseTabs.Panel className={cn("py-4", className)} {...props} />;
}
