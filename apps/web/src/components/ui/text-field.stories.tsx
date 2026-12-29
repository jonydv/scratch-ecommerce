import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { TextField } from "./text-field";

const meta = {
  title: "Base/TextField",
  component: TextField,
  args: { label: "Email", name: "email", type: "email", autoComplete: "email" },
} satisfies Meta<typeof TextField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    await userEvent.tab();
    const input = canvas.getByRole("textbox", { name: "Email" });
    await expect(input).toHaveFocus();
    await userEvent.keyboard("ana@example.com");
    await expect(input).toHaveValue("ana@example.com");
  },
};

export const WithDescription: Story = {
  args: { description: "Te enviamos ahí los datos del pedido." },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole("textbox")).toHaveAccessibleDescription(
      "Te enviamos ahí los datos del pedido.",
    );
  },
};

export const WithError: Story = {
  args: { error: "Falta el símbolo @. Revisá la dirección." },
  play: async ({ canvas }) => {
    const input = canvas.getByRole("textbox");
    await expect(input).toHaveAttribute("aria-invalid", "true");
    await expect(input).toHaveAccessibleDescription("Falta el símbolo @. Revisá la dirección.");
  },
};

export const Disabled: Story = { args: { disabled: true, defaultValue: "ana@example.com" } };
