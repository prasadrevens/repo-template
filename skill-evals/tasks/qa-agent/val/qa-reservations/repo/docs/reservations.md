# Reservations

- `reserve(cart, items, now)` holds stock for a cart for 15 minutes. `items` maps sku to quantity.
- It holds everything or nothing. If any sku is short it raises `OutOfStock`, whose `.short` maps every short sku to
  how many are missing.
- Reserving again for the same cart replaces its earlier hold and starts a new 15 minutes. The cart's own earlier hold
  never counts against it. If the new request fails, the earlier hold stays as it was.
- A hold ends at exactly 15 minutes. Ended holds free their stock.
- `confirm(cart, now)` turns a hold into a sale: stock goes down for good. An ended or unknown hold raises `KeyError`.
- `available(sku, now)` is stock minus live holds. An unknown sku has 0.
- Quantities below 1 raise `ValueError`.
