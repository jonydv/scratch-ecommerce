# 0017. Map point and saved addresses

Date: 2026-12-30. Status: accepted.

## Why

Many houses have no number, so a typed address is not enough to deliver. The plan already asks for a point on a map (`06-shipping.md`).

## Decided

- **The point is optional.** It comes from the phone's location or from tapping a map, and never blocks a purchase. Both coordinates or none.
- **Leaflet 1.9 with OpenStreetMap tiles.** No account and no key. The map is loaded only for whoever opens it.
- **Keyboard:** the map moves with the arrows and a button puts the point in the middle, so nothing needs dragging.
- **The order keeps its own copy** of the point, like the rest of the address. "Cómo llegar" goes to it when it exists.
- **Saved addresses:** the checkout offers the ones of the chosen locality and can save a new one. A repeated one, or one over the limit, is left out without stopping the order.

## To know before opening

- The browser asks `tile.openstreetmap.org` for the tiles, so OpenStreetMap sees the visitor's IP and the area looked at. It is the one request that does not go through Next.js, and the privacy policy has to say so.
- Its [usage policy](https://operations.osmfoundation.org/policies/tiles/) allows light use with credit and gives no guarantee. With more traffic, choose a paid tile provider; only `TILE_URL` and the credit change.
- Tests block those requests.
- Coordinates are personal data: they are deleted with the saved address. Orders keep theirs, as they keep the address.
