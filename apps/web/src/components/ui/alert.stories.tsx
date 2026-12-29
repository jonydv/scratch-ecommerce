import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect } from "storybook/test";
import { Alert } from "./alert";

const meta = {
  title: "Base/Alert",
  component: Alert,
  args: { title: "Repartimos martes y viernes", children: "Pedí antes de la hora de corte." },
} satisfies Meta<typeof Alert>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Info: Story = {};
export const Success: Story = { args: { variant: "success", title: "Pago confirmado" } };
export const Warning: Story = { args: { variant: "warning", title: "Queda una sola unidad" } };

export const Danger: Story = {
  args: { variant: "danger", title: "No pudimos cobrar", children: "Probá con otra tarjeta." },
  play: async ({ canvas }) => {
    await expect(canvas.getByRole("alert")).toHaveTextContent("No pudimos cobrar");
  },
};
