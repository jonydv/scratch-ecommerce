import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { Checkbox } from "./checkbox";

const meta = {
  title: "Base/Checkbox",
  component: Checkbox,
  args: { label: "Quiero recibir novedades por email", name: "newsletter" },
} satisfies Meta<typeof Checkbox>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    const checkbox = canvas.getByRole("checkbox", { name: "Quiero recibir novedades por email" });
    await userEvent.tab();
    await expect(checkbox).toHaveFocus();
    await userEvent.keyboard(" ");
    await expect(checkbox).toBeChecked();
  },
};

export const Checked: Story = { args: { defaultChecked: true } };

export const WithError: Story = {
  args: { error: "Para seguir tenés que aceptar los términos." },
};

export const Disabled: Story = { args: { disabled: true } };
