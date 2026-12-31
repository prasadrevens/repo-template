# Delivery files

CSV with the header `delivery_id,sku,qty`.

- `delivery_id` names one delivery. A supplier may send the same delivery again, sometimes in a different file
  next to new ones. A delivery counts once.
- One delivery may list the same `sku` on several lines (one line per pallet). All of them count.
- `sku` is compared in upper case, without spaces around it.
- `qty` is a whole number above zero. Returns are handled elsewhere.
- If any line of a delivery is bad, the whole delivery is held back. Other deliveries in the file still go in.
- Ops reads the return value: a dict with `imported` and `skipped` (lists of delivery ids, in file order) and
  `errors` (a list of strings, each naming the line number in the file; the header is line 1).
