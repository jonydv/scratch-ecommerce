import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect } from "storybook/test";
import { Price } from "./price";

const meta = {
  title: "Store/Price",
  component: Price,
  args: { cents: 1_500_000 },
} satisfies Meta<typeof Price>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Whole: Story = {
  play: async ({ canvas }) => {
    await expect(canvas.getByText(/15\.000$/)).toBeVisible();
  },
};

export const Discounted: Story = {
  args: { cents: 1_200_000, originalCents: 1_500_000 },
  play: async ({ canvas }) => {
    await expect(canvas.getByText(/15\.000$/).tagName).toBe("S");
    await expect(canvas.getByText("Precio anterior")).toBeInTheDocument();
  },
};

export const WithCents: Story = {
  args: { cents: 150_050 },
  play: async ({ canvas }) => {
    await expect(canvas.getByText(/1\.500,50$/)).toBeVisible();
  },
};
