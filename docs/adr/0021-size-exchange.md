# 0021. Changing an article for another size or colour

- Status: proposed, to be reviewed
- Date: 2026-12-30

## Context

The plan includes, in the first version, an exchange made from the backoffice. The store has no products yet, so it was built in its smallest form.

## Choices taken

- **Who starts it:** the staff, from a delivered order, when the customer asks. Permission `manage_orders`.
- **What is offered:** other active variants of the same product, at the same price and with stock. No money moves.
- **One visit:** the courier hands the new article over and brings the old one back. The new one is held from the start.
- **States:** `scheduled` → `handed_over` → `exchanged`, or `cancelled` before the visit.
- **Stock:** the new one leaves at the visit (`exchange`); the old one returns after inspection (`return`), unless damaged.
- **The order:** at the visit its line becomes the new variant, so a later return brings back what the customer has. The exchange keeps what it was before.
- **One at a time:** an order has one open exchange, and none while an arrepentimiento is in progress. Asking for one cancels a visit not yet made.
- **Emails:** to the customer when the visit is arranged and when it fails.

## To confirm

- How long after delivery an exchange is accepted. No limit is enforced: the staff decide.
- Whether the 10 days of the arrepentimiento start again with the new article (question for a lawyer). Today they count from the first delivery.
- Changing for a different price, which needs charging or refunding the difference. Not built.
