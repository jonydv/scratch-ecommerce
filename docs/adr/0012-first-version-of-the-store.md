# 0012. First version of the store

- Status: proposed, to be reviewed
- Date: 2026-12-29

## Context

Stage 3 was started without the payment sandbox keys and with several values still undecided. Everything that did not depend on them was built. Where the plan did not say, the simplest choice was taken. This record lists those choices so that a person can accept or change them.

## Choices taken

- **Cart:** kept by the API and found by a token in a cookie, with or without an account. At most 20 units a line and 50 lines.
- **Delivery date:** the next delivery day of the locality after today. No cut-off hour.
- **Delivery fees:** empty until someone writes them in the backoffice. None was invented.
- **Promotions:** a percentage (at most 90) or a fixed price, on a product or a category, between two days of store time. When several apply, the best one wins. The old price shown comes from the price history.
- **Information pages:** fixed addresses, plain text, empty and unpublished until written. No legal text was drafted.
- **Addresses:** street, optional number, a required reference and phone, at most 5 an account. They can be added and removed, not edited. The point on a map that the plan asks for waits for a map provider.
- **Store time:** Argentina as a fixed UTC-3.

## Not built

- Checkout, orders and payments. They need the sandbox keys and `STOCK_RESERVATION_MINUTES`.
- Invoicing.
- A new visual style. The proposals are in [`docs/design/propuesta.html`](../design/propuesta.html); none was applied.
