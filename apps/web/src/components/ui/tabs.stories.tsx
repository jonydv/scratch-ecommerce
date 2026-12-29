import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, userEvent, waitFor } from "storybook/test";
import { Tabs, TabsList, TabsPanel, TabsTab } from "./tabs";

const meta = {
  title: "Base/Tabs",
  component: Tabs,
  render: (args) => (
    <Tabs defaultValue="description" {...args}>
      <TabsList aria-label="Información del producto">
        <TabsTab value="description">Descripción</TabsTab>
        <TabsTab value="sizes">Guía de talles</TabsTab>
        <TabsTab value="reviews" disabled>
          Opiniones
        </TabsTab>
      </TabsList>
      <TabsPanel value="description">Remera de algodón.</TabsPanel>
      <TabsPanel value="sizes">S, M y L.</TabsPanel>
    </Tabs>
  ),
} satisfies Meta<typeof Tabs>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {
  play: async ({ canvas }) => {
    await userEvent.tab();
    await expect(canvas.getByRole("tab", { name: "Descripción" })).toHaveFocus();
    await userEvent.keyboard("{ArrowRight}");
    await waitFor(() => expect(canvas.getByRole("tab", { name: "Guía de talles" })).toHaveFocus());
    await userEvent.keyboard("{Enter}");
    await expect(await canvas.findByText("S, M y L.")).toBeVisible();
  },
};
