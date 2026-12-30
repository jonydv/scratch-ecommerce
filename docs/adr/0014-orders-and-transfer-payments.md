# 0014. Orders and transfer payments through Talo

Date: 2026-12-30. Status: accepted for the sandbox; to be reviewed before real money.

## Decided

- **Buying needs no account.** The order page opens with a link whose token is derived from the order id.
- **The order keeps a copy** of names, prices, address and delivery date.
- **Stock:** reserved for 24 hours. An expired reservation stops counting by itself.
- **Confirmation:** only when Talo's API says `SUCCESS` for that payment and amount. A notice only makes the API ask.
- **Another amount:** the order stays unpaid and a person accepts it, giving a reason (`docs/plan/03-domain-model-and-states.md`).
- **Late payment:** revives the order if the stock is still there.
- **Abuse:** at most 3 unpaid orders per email.
- **Without notices** (local machines): the API asks Talo when someone looks at the order.

## Observed in the Talo sandbox

- The CVU comes in `quotes[0].address`, unlike some examples of their documentation.
- Creating a payment again with the same `external_id` returns the same one.
- After `UNDERPAID`, a second transfer for the rest turns it into `SUCCESS`.
- Tolerance and overpayment are settings of the account (0, and assigned above 10%).

## Not built

- Refunds, cancellation and the states after `paid`.
- Card payments and invoicing.
- A rate limit per visitor on checkout.
- An email when an order expires.

## Before deploying

- Add the `TALO_*` secrets to Terraform, and a scheduled call to `POST /internal/events/order-expirations`.
- Set `API_PUBLIC_URL`, so that Talo sends its notices, and check that Cloud Run lets `/webhooks/talo` in.
- Talo's documentation shows no signature for its notices; that is why they are never trusted.
