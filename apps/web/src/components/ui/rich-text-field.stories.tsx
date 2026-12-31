import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent, waitFor } from "storybook/test";
import { RichTextField } from "./rich-text-field";

const meta = {
  title: "Base/RichTextField",
  component: RichTextField,
  args: {
    label: "Descripción",
    name: "description",
    defaultValue:
      "<h2>Algodón</h2><p>Suave y <strong>fresco</strong>.</p><ul><li>Lavable</li></ul>",
  },
} satisfies Meta<typeof RichTextField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas, canvasElement }) => {
    const box = await waitFor(() => canvas.getByRole("textbox", { name: "Descripción" }));
    await userEvent.click(box);
    await userEvent.click(canvas.getByRole("button", { name: "Negrita" }));
    await userEvent.keyboard("Nuevo ");
    const sent = canvasElement.querySelector<HTMLInputElement>("input[name=description]");
    await waitFor(() => expect(sent?.value).toContain("<strong>Nuevo"));
  },
};
