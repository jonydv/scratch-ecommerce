# 0019. Botón de arrepentimiento and returns

Date: 2026-12-30. Status: parts A and B built.

Sources: `docs/plan/14-legal-and-tax.md`, `03-domain-model-and-states.md`, `06-shipping.md`, `07-auth-and-permissions.md`.

## Parts

- **A.** The request, bringing the product back, stock, and a refund made by hand in Talo and recorded in the backoffice.
- **B.** The refund sent through [Talo's API](https://docs.talo.com.ar/transfers/refunds). To be tried in the sandbox first: its documentation does not say that refunds work there, what they cost, or which account receives the money.
- Later: size exchange and partial returns.

## Refunds in Talo's sandbox (tried 2026-12-30)

- `FULL` returns everything received, also when the payment was under or over the price.
- `PARTIAL` can be repeated up to what was received; more answers 409 `refund.amount.exceeds.payment.amount`.
- A second `FULL` answers 409 `refund.already.pending` at once, and `payment.not.refundable` later. Without money: `payment.no.inbound.transactions`.
- Each refund is listed in `refunds[]` with `refund_status`; most are `SUCCESS` at once and some stay `PENDING` for a moment. `FAILED` could not be provoked.
- `payment_status` and `total_paid` do not change after a refund.
- Still unknown: fees, time limit, which account receives the money, whether production needs balance. The documentation names no idempotency key.

## How the refund is sent (part B)

- An `admin` confirms it from the procedure. Always `FULL`.
- The store asks Talo for the payment before and after sending, since there is no idempotency key: a refund already there is taken up, not sent again.
- The payment goes `refund_pending` until Talo says `SUCCESS`, then `refunded`; if Talo says `FAILED`, `refund_failed`, and it can be sent again.
- A pending one is asked about when the procedure or the order page is looked at. Nothing asks on a schedule yet, so the customer's email waits until then.
- Recording a transfer made by other means stays, for when Talo cannot.

## The request

- "Botón de arrepentimiento" in the footer of every store page, and on the order page. Page `/arrepentimiento`. No account needed.
- From the form: order number and email, and an optional reason. From the order link: nothing else to type.
- A number that does not match the email gets the same answer as one that does not exist. Attempts are limited.
- When accepted, a procedure number is shown and emailed to the order's address, and the store is told.
- Asking again for the same order gives the same procedure. One open procedure per order.
- **Time limit:** any time before delivery, and up to 10 calendar days after it, counted in Argentina's time. Later, no procedure is opened and the page points to the contact page.

## What happens, by order state

| Order | At once | Then |
| --- | --- | --- |
| `pending_payment`, `expired`, nothing received | Order `cancelled`, stock released | Procedure `closed` |
| `pending_payment`, `expired`, some money received | Order `cancelled`, stock released | `approved`, waits for the refund |
| `paid`, `preparing` | Order `cancelled`, leaves the route, stock comes back | `approved`, waits for the refund |
| `in_transit` | Marked "do not deliver" | The courier brings it back: `delivery_failed`, then as below |
| `delivery_failed` | No new attempt | Inspected at the store |
| `delivered`, within the limit | A pickup date on the next run | Pickup, inspection, refund |

## The procedure

States: `approved` → `collected` → `inspected` → `refunded`, or `closed`. The plan's `requested` is passed at once, because a valid request cannot be refused.

1. **Pickup:** in "Reparto", next to the deliveries. "Retirado", or "No se pudo" with a reason, which moves it to the next run.
2. **Inspection:** whoever prepares says it is fine (it goes back into stock) or damaged (it does not, with a note). The order becomes `returned`. A damaged product stays for a person to decide; the system refuses nothing by itself.
3. **Refund:** an `admin`, with a note of the transfer. The amount is what was actually received, shipping included. The order's payment becomes `refunded`.
4. **Closing:** if the customer changes their mind before the pickup or the refund of a delivered order, a person closes it with a note.

## Cases that must not slip through

- An open procedure refuses preparing, dispatching, "leave with everything" and delivering, even from a screen loaded before.
- Money that arrives for a cancelled order is still noticed, and shows under "Con problema".
- Two requests at once, or a request while the courier delivers: the order row is locked, and whoever comes second sees the new state.
- A refund is recorded once.

## Who can do what

| Step | Permission |
| --- | --- |
| See procedures | `view_orders`; `prepare_orders` sees them without the money |
| Pickup | `deliver_orders` |
| Inspection | `prepare_orders` |
| Close | `manage_orders` |
| Record a refund | new `refund_orders`, only `admin` until there is a limit for others |

## Screens and emails

- Backoffice "Arrepentimientos": open ones first, oldest first, with their age. The order detail shows the procedure and its next step.
- Emails to the customer: received, pickup date, new date after a failed pickup, refunded. To the store: a new request.

## Changes to the database and settings

- New table `return_requests` (module `returns`), one open per order.
- Order state `cancelled`, stock movement reason `return`, payment state `refunded`.
- `STORE_NOTIFICATIONS_EMAIL`: where the store is told. Empty sends nothing.

## Additions to the plan

- `pending_payment` and `expired` → `cancelled`: the plan only cancels paid orders.
- Procedure state `closed`, for one with nothing to return or withdrawn by the customer.

## Limits of part A

- A transfer that arrives after a refund was recorded is not noticed by the store; Talo's panel shows it.
- A purchase taken back after the goods of a delivered order were inspected cannot be closed: a person settles it by hand.
- An order returned after two failed deliveries, with no request, still has its stock and money settled by hand.

## For the lawyer before opening

What to do with a damaged product, whether some products are excluded, and from when the 10 days count, and whether a button in the footer is visible enough on the home page (the plan puts it there).
