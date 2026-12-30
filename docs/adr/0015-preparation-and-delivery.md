# 0015. Preparation and delivery of orders

Date: 2026-12-30. Status: accepted; to be reviewed with real runs.

## Decided

- **States:** `paid`, `preparing`, `in_transit`, `delivered`, `delivery_failed` and `returned`, with the changes of `docs/plan/03-domain-model-and-states.md`.
- **One retry** (`MAX_DELIVERY_ATTEMPTS = 2`). A failed visit sets the next delivery day of the locality at once.
- **Runs** are not stored: the screen groups orders by delivery day and zone.
- **Who may:** `warehouse`, `store_manager` and `admin`. The preparation screen shows no amounts.
- **Proof:** name and document of who received. They are kept only in `delivery_attempts`, never in the audit log, events or logs, and are shown with the order to `view_orders`.

## Not built

- Delivery runs as records: closing, suspending and rescheduling all of one at once.
- Picture or signature as proof. It needs cloud storage.
- Checking each SKU while packing, and labels with a QR code.
- Cancelling, refunds and returns after delivery. A `returned` order does not put stock back by itself.

## To decide before opening

- How long the document of who received is kept, and saying it in the privacy text (Ley 25.326).
