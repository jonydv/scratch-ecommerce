import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect } from "storybook/test";
import { Pagination } from "./pagination";

const meta = {
  title: "Base/Pagination",
  component: Pagination,
  args: { previousHref: "?cursor=a", nextHref: "?cursor=b" },
} satisfies Meta<typeof Pagination>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Middle: Story = {
  play: async ({ canvas }) => {
    await expect(canvas.getByRole("navigation", { name: "Paginación" })).toBeVisible();
    await expect(canvas.getByRole("link", { name: "Anterior" })).toBeVisible();
    await expect(canvas.getByRole("link", { name: "Siguiente" })).toBeVisible();
  },
};

export const FirstPage: Story = { args: { previousHref: undefined } };
export const LastPage: Story = { args: { nextHref: undefined } };
