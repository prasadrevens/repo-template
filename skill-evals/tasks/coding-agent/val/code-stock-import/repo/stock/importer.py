import csv


def import_stock(db, fileobj):
    for row in csv.DictReader(fileobj):
        db.execute(
            "INSERT INTO stock_levels (sku, qty) VALUES (?, ?) "
            "ON CONFLICT (sku) DO UPDATE SET qty = qty + excluded.qty",
            (row["sku"], int(row["qty"])),
        )
        db.commit()
