import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { TextareaField } from "./textarea-field";

const meta = {
  title: "Base/TextareaField",
  component: TextareaField,
  args: { label: "Descripción", name: "description" },
} satisfies Meta<typeof TextareaField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    const box = canvas.getByRole("textbox", { name: "Descripción" });
    await userEvent.type(box, "Cerámica esmaltada.");
    await expect(box).toHaveValue("Cerámica esmaltada.");
  },
};

export const WithError: Story = {
  args: { error: "Escribí una descripción para publicar el producto." },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole("textbox")).toHaveAttribute("aria-invalid", "true");
  },
};

export const Disabled: Story = { args: { disabled: true } };
