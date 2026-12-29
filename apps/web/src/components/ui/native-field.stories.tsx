import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { NativeCheckbox, NativeTextField } from "./native-field";

const meta = {
  title: "Base/NativeField",
  component: NativeTextField,
  args: { label: "Tu email", name: "email", type: "email", required: true },
} satisfies Meta<typeof NativeTextField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Text: Story = {
  play: async ({ canvas }) => {
    const input = canvas.getByRole("textbox", { name: "Tu email" });
    await userEvent.type(input, "ana@example.com");
    await expect(input).toHaveValue("ana@example.com");
  },
};

export const Checkbox: Story = {
  render: () => <NativeCheckbox label="Acepto que me avisen." name="consent" />,
  play: async ({ canvas }) => {
    const box = canvas.getByRole("checkbox", { name: "Acepto que me avisen." });
    await userEvent.click(box);
    await expect(box).toBeChecked();
  },
};
