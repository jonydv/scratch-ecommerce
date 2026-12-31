"use client";

import { type Editor, EditorContent, useEditor, useEditorState } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { Bold, Heading2, Heading3, Italic, Link2, List, ListOrdered } from "lucide-react";
import { useTranslations } from "next-intl";
import { type KeyboardEvent, type ReactNode, useId, useState } from "react";
import { cn } from "@/lib/utils";
import { Button } from "./button";
import { controlClassName, TextField } from "./text-field";

type Props = {
  label: ReactNode;
  description?: ReactNode;
  /** The name under which the HTML is sent with the form. */
  name: string;
  defaultValue?: string;
  className?: string;
};

// What app/core/rich_text.py keeps. The rest of the kit is turned off.
const EXTENSIONS = [
  StarterKit.configure({
    blockquote: false,
    code: false,
    codeBlock: false,
    horizontalRule: false,
    strike: false,
    underline: false,
    trailingNode: false,
    heading: { levels: [2, 3] },
    link: { openOnClick: false },
  }),
];

const TOOLS = [
  { name: "bold", icon: Bold, run: (e: Editor) => e.chain().focus().toggleBold().run() },
  { name: "italic", icon: Italic, run: (e: Editor) => e.chain().focus().toggleItalic().run() },
  {
    name: "heading",
    icon: Heading2,
    run: (e: Editor) => e.chain().focus().toggleHeading({ level: 2 }).run(),
  },
  {
    name: "subheading",
    icon: Heading3,
    run: (e: Editor) => e.chain().focus().toggleHeading({ level: 3 }).run(),
  },
  { name: "list", icon: List, run: (e: Editor) => e.chain().focus().toggleBulletList().run() },
  {
    name: "numbered",
    icon: ListOrdered,
    run: (e: Editor) => e.chain().focus().toggleOrderedList().run(),
  },
] as const;

/** An address of the store or of another site. A bare "example.com" gets https. */
function address(value: string) {
  const link = value.trim();
  if (!link || link.startsWith("/") || /^(https?|mailto):/i.test(link)) return link;
  return `https://${link}`;
}

// The same function on every render, so it only moves the focus when the field appears.
const focusOnOpen = (element: HTMLElement | null) => element?.focus();

function ToolButton(props: {
  label: string;
  pressed: boolean;
  onClick: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={props.label}
      aria-pressed={props.pressed}
      title={props.label}
      onClick={props.onClick}
      className={cn(
        "flex size-control cursor-pointer items-center justify-center rounded-md border",
        // A border and not only a colour, for the one in use.
        props.pressed
          ? "border-primary bg-accent text-on-accent ring-2 ring-primary"
          : "border-transparent hover:bg-surface",
      )}
    >
      {props.children}
    </button>
  );
}

function Toolbar({ editor }: { editor: Editor }) {
  const t = useTranslations("richText");
  const [link, setLink] = useState<string>();
  const active = useEditorState({
    editor,
    selector: ({ editor: e }) => ({
      bold: e.isActive("bold"),
      italic: e.isActive("italic"),
      heading: e.isActive("heading", { level: 2 }),
      subheading: e.isActive("heading", { level: 3 }),
      list: e.isActive("bulletList"),
      numbered: e.isActive("orderedList"),
      link: e.isActive("link"),
    }),
  });

  function apply(value: string) {
    const chain = editor.chain().focus().extendMarkRange("link");
    const href = address(value);
    if (!href) chain.unsetLink().run();
    // With nothing selected, the address itself is the text of the link.
    else if (editor.state.selection.empty && !active.link) {
      chain
        .insertContent({ type: "text", text: href, marks: [{ type: "link", attrs: { href } }] })
        .run();
    } else chain.setLink({ href }).run();
    setLink(undefined);
  }

  function onKeyDown(event: KeyboardEvent) {
    // Enter applies the link. It must not send the whole form.
    if (event.key !== "Enter") return;
    event.preventDefault();
    apply(link ?? "");
  }

  return (
    <div className="flex flex-col gap-2 border-b border-divider p-1">
      <div role="group" aria-label={t("toolbar")} className="flex flex-wrap gap-1">
        {TOOLS.map(({ name, icon: Icon, run }) => (
          <ToolButton key={name} label={t(name)} pressed={active[name]} onClick={() => run(editor)}>
            <Icon aria-hidden className="size-indicator" />
          </ToolButton>
        ))}
        <ToolButton
          label={t("link")}
          pressed={active.link}
          onClick={() =>
            setLink(link === undefined ? (editor.getAttributes("link").href ?? "") : undefined)
          }
        >
          <Link2 aria-hidden className="size-indicator" />
        </ToolButton>
      </div>
      {link !== undefined && (
        <div className="flex flex-wrap items-end gap-2 p-1">
          <TextField
            className="grow"
            label={t("address")}
            value={link}
            onValueChange={setLink}
            onKeyDown={onKeyDown}
            ref={focusOnOpen}
          />
          <Button type="button" variant="secondary" onClick={() => apply(link)}>
            {t("apply")}
          </Button>
          <Button type="button" variant="ghost" onClick={() => apply("")}>
            {t("remove")}
          </Button>
        </div>
      )}
    </div>
  );
}

/** Text with a little format. The HTML travels in a hidden field of the form. */
export function RichTextField({ label, description, name, defaultValue = "", className }: Props) {
  const id = useId();
  const [value, setValue] = useState(defaultValue);
  const editor = useEditor({
    extensions: EXTENSIONS,
    content: defaultValue,
    // Only in the browser: the server has no document to edit.
    immediatelyRender: false,
    editorProps: {
      attributes: {
        role: "textbox",
        "aria-multiline": "true",
        "aria-labelledby": `${id}-label`,
        ...(description ? { "aria-describedby": `${id}-description` } : {}),
        class: "rich-text min-h-editor px-4 py-2 rounded-b-md",
      },
    },
    onUpdate: ({ editor: e }) => setValue(e.isEmpty ? "" : e.getHTML()),
  });

  return (
    <div className={cn("flex flex-col gap-1", className)}>
      <span id={`${id}-label`} className="text-sm font-medium">
        {label}
      </span>
      {description && (
        <span id={`${id}-description`} className="text-sm text-text-muted">
          {description}
        </span>
      )}
      <div className={cn(controlClassName, "px-0")}>
        {editor && <Toolbar editor={editor} />}
        <EditorContent editor={editor} />
      </div>
      <input type="hidden" name={name} value={value} />
    </div>
  );
}
