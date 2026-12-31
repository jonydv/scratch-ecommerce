import { cn } from "@/lib/utils";

/**
 * Formatted text written by the staff. Only for HTML that the API has cleaned
 * (app/core/rich_text.py): it is shown as it comes. Nothing else may use it.
 */
export function RichText({ html, className }: { html: string; className?: string }) {
  return <div className={cn("rich-text", className)} dangerouslySetInnerHTML={{ __html: html }} />;
}
