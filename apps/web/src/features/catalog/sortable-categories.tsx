"use client";

import { GripVertical } from "lucide-react";
import { useTranslations } from "next-intl";
import { type DragEvent, type ReactNode, useOptimistic, useState, useTransition } from "react";
import { cn } from "@/lib/utils";
import { reorderCategoriesAction } from "./actions";
import { Outcome } from "./form-shell";
import { moved } from "./moved";
import type { CatalogState } from "./state";

type Item = { id: string; content: ReactNode };

/**
 * Rows that can be dragged into place with a mouse. Each one keeps its button to move it,
 * for the keyboard and for touch screens (WCAG 2.5.7).
 */
export function SortableCategories({ items }: { items: Item[] }) {
  const t = useTranslations("catalog.categories");
  const [ids, setIds] = useOptimistic(items.map((item) => item.id));
  const [dragged, setDragged] = useState("");
  const [target, setTarget] = useState("");
  const [state, setState] = useState<CatalogState>({});
  const [, startTransition] = useTransition();

  function end() {
    setDragged("");
    setTarget("");
  }

  function drop(event: DragEvent, onto: string) {
    // A file dropped on a row is for its own drop area.
    if (!dragged) return;
    event.preventDefault();
    const next = moved(ids, dragged, onto);
    end();
    if (next === ids) return;
    startTransition(async () => {
      setIds(next);
      setState(await reorderCategoriesAction(next));
    });
  }

  return (
    <>
      <p className="hidden text-sm text-text-muted pointer-fine:block">{t("dragHint")}</p>
      <Outcome state={state.error ? state : {}} />
      <ul className="flex flex-col divide-y divide-divider">
        {ids.map((id) => (
          <li
            key={id}
            onDragOver={(event) => {
              if (!dragged) return;
              event.preventDefault();
              setTarget(id);
            }}
            onDrop={(event) => drop(event, id)}
            className={cn(
              "flex items-start gap-3 py-3",
              dragged === id && "opacity-50",
              target === id && dragged !== id && "bg-surface",
            )}
          >
            {/* Only a shortcut for the mouse, so it is not announced. */}
            <span
              aria-hidden
              data-handle
              draggable
              onDragStart={(event) => {
                const row = event.currentTarget.parentElement!;
                event.dataTransfer.effectAllowed = "move";
                // Firefox does not start a drag without data.
                event.dataTransfer.setData("text/plain", id);
                event.dataTransfer.setDragImage(row, 0, 0);
                setDragged(id);
              }}
              onDragEnd={end}
              className="hidden size-control shrink-0 cursor-grab items-center justify-center text-text-muted pointer-fine:flex"
            >
              <GripVertical className="size-6" />
            </span>
            <div className="flex w-full flex-col items-start gap-2">
              {items.find((item) => item.id === id)?.content}
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
