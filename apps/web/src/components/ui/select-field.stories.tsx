import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent } from "storybook/test";
import { SelectField } from "./select-field";

const meta = {
  title: "Base/SelectField",
  component: SelectField,
  args: {
    label: "Localidad",
    name: "locality",
    placeholder: "Elegí tu localidad",
    options: [
      { value: "cortaderas", label: "Cortaderas" },
      { value: "merlo", label: "Villa de Merlo" },
    ],
  },
} satisfies Meta<typeof SelectField>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    const select = canvas.getByRole("combobox", { name: "Localidad" });
    await expect(select).toHaveValue("");
    await userEvent.selectOptions(select, "merlo");
    await expect(select).toHaveValue("merlo");
  },
};

export const WithError: Story = {
  args: { error: "Elegí una localidad para calcular el envío." },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole("combobox")).toHaveAttribute("aria-invalid", "true");
  },
};

export const Disabled: Story = { args: { disabled: true } };
