import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { RadioGroup } from "./radio-group";

const meta = {
  title: "Base/RadioGroup",
  component: RadioGroup,
  args: {
    legend: "Medio de pago",
    name: "method",
    defaultValue: "card",
    options: [
      { value: "card", label: "Tarjeta" },
      { value: "transfer", label: "Transferencia" },
    ],
  },
} satisfies Meta<typeof RadioGroup>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    await expect(canvas.getByRole("radiogroup", { name: "Medio de pago" })).toBeVisible();
    await userEvent.tab();
    await expect(canvas.getByRole("radio", { name: "Tarjeta" })).toHaveFocus();
    await userEvent.keyboard("{ArrowDown}");
    await expect(canvas.getByRole("radio", { name: "Transferencia" })).toBeChecked();
  },
};

export const WithError: Story = {
  args: { defaultValue: undefined, error: "Elegí cómo vas a pagar." },
};

export const Disabled: Story = { args: { disabled: true } };
