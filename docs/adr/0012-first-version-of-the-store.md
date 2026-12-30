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

## Added on 2026-12-30

- **Banners:** at most three, all in view (side by side on a computer, stacked on a phone). Title and button go under the picture, never inside it. The picture for phones is optional.
- **Home blocks:** what is on sale appears by itself; featured products are marked in the product form; "how to buy" lists the delivery days of each locality.
- **Catalogue:** sorting by newest or price, and filtering by sale and stock. Filtering by size or colour is not built.
- **Free delivery:** from a subtotal of products, per locality, empty by default. The cart shows it; checkout will have to apply it.
- **Closed days:** a day without delivery applies to every locality.
- **Cut-off (provisional):** 18:00 of the day before the run, the same for every locality (`DELIVERY_CUTOFF_HOUR`). To be reviewed with real runs.

## Not built

- Checkout, orders and payments. They need the sandbox keys. Stock stays reserved while the payment is open, for the times of `docs/plan/02-architecture.md` (30 minutes by card, 24 hours by transfer).
- Invoicing.
- A new visual style. It was chosen later: see ADR 0013.
