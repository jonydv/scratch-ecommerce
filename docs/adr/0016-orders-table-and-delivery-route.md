# 0016. Orders table and delivery route

Date: 2026-12-30. Status: accepted. Replaces the preparation screen of ADR 0015.

## Why

Two screens showed the same orders in different ways, and it was not clear how to move one forward. Today one person prepares and another delivers; later there will be a courier who only sees the route.

## Decided

- **One screen per task.** "Pedidos" (a table with quick filters and search, and a detail with every step) and "Reparto" (cards for a phone).
- **The handover** is the state `preparing`, shown as "Preparado": packed and ready to leave.
- **Two permissions:** `prepare_orders` and `deliver_orders` replace `fulfil_orders`. A courier role will only get the second.
- **Money** is left out of the answers for whoever does not have `view_orders`, and so is the proof of delivery.
- **Directions** open the typed address in Google Maps. It is approximate until the customer can mark a pin.

## Next

A map pin and saved addresses in the checkout, then drag and drop for photos and category order.
