import csv


def _parse(row):
    did, sku = (row.get("delivery_id") or "").strip(), (row.get("sku") or "").strip().upper()
    if not did or not sku:
        raise ValueError("missing delivery_id or sku")
    try:
        qty = int(row.get("qty") or "")
    except ValueError:
        raise ValueError(f"qty {row.get('qty')!r} is not a whole number") from None
    if qty <= 0:
        raise ValueError(f"qty {qty} is not above zero")
    return did, sku, qty


def import_stock(db, fileobj):
    deliveries, bad, errors = {}, set(), []
    reader = csv.DictReader(fileobj)
    for row in reader:
        did = (row.get("delivery_id") or "").strip()
        if did:
            deliveries.setdefault(did, [])
        try:
            _, sku, qty = _parse(row)
            deliveries[did].append((sku, qty))
        except ValueError as e:
            bad.add(did)
            errors.append(f"line {reader.line_num}: {e}")
    result = {"imported": [], "skipped": [], "errors": errors}
    for did, rows in deliveries.items():
        if did in bad:
            continue
        with db:
            new = db.execute("INSERT OR IGNORE INTO imported_deliveries VALUES (?)", (did,)).rowcount
            if new:
                db.executemany(
                    "INSERT INTO stock_levels (sku, qty) VALUES (?, ?) "
                    "ON CONFLICT (sku) DO UPDATE SET qty = qty + excluded.qty", rows)
        result["imported" if new else "skipped"].append(did)
    return result
