import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { FileField } from "./file-field";

const meta = {
  title: "Base/FileField",
  component: FileField,
  args: { label: "Elegir fotos", description: "O arrastralas hasta acá.", multiple: true },
} satisfies Meta<typeof FileField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    const input = canvas.getByLabelText<HTMLInputElement>("Elegir fotos");
    await userEvent.upload(input, new File(["x"], "taza.png", { type: "image/png" }));
    await expect(input.files).toHaveLength(1);
  },
};

export const Disabled: Story = { args: { disabled: true } };
