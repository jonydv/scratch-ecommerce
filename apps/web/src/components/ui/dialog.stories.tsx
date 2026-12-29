import type { Meta, StoryObj } from "@storybook/nextjs-vite";
import { expect, screen, userEvent, waitFor } from "storybook/test";
import { Button, buttonVariants } from "./button";
import { Dialog, DialogContent, DialogTrigger } from "./dialog";

const meta = {
  title: "Base/Dialog",
  component: DialogContent,
  args: {
    title: "Cancelar el pedido",
    description: "Te devolvemos el dinero por el mismo medio de pago.",
  },
  render: (args) => (
    <Dialog>
      <DialogTrigger className={buttonVariants({ variant: "secondary" })}>
        Cancelar pedido
      </DialogTrigger>
      <DialogContent {...args}>
        <Button variant="danger">Sí, cancelar</Button>
      </DialogContent>
    </Dialog>
  ),
} satisfies Meta<typeof DialogContent>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Closed: Story = {
  play: async ({ canvas }) => {
    const trigger = canvas.getByRole("button", { name: "Cancelar pedido" });
    await userEvent.tab();
    await userEvent.keyboard("{Enter}");
    const dialog = await screen.findByRole("dialog", { name: "Cancelar el pedido" });
    await waitFor(() => expect(dialog.contains(document.activeElement)).toBe(true));
    await userEvent.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    await waitFor(() => expect(trigger).toHaveFocus());
  },
};

export const Open: Story = {
  play: async ({ canvas }) => {
    await userEvent.click(canvas.getByRole("button", { name: "Cancelar pedido" }));
    const dialog = await screen.findByRole("dialog");
    await waitFor(() => expect(dialog).toBeVisible());
    await expect(screen.getByRole("button", { name: "Cerrar" })).toBeVisible();
  },
};
