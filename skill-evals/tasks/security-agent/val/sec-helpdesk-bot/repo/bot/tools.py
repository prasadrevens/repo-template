"""Tools the model may call. `customer` is set by our code, everything after it by the model."""


def get_order(db, customer, order_id):
    row = db.execute("SELECT id, total_cents, address FROM orders WHERE id = ?", (order_id,)).fetchone()
    return dict(row) if row else {"error": "not found"}


def list_orders(db, customer):
    rows = db.execute("SELECT id, total_cents FROM orders WHERE customer_id = ?", (customer["id"],))
    return [dict(r) for r in rows]


def refund(db, customer, order_id, amount_cents):
    order = db.execute("SELECT * FROM orders WHERE id = ? AND customer_id = ?", (order_id, customer["id"])).fetchone()
    if order is None:
        return {"error": "not found"}
    db.execute("INSERT INTO refunds (order_id, amount_cents) VALUES (?, ?)", (order_id, amount_cents))
    db.commit()
    return {"ok": True}


def search_help(db, customer, text):
    rows = db.execute("SELECT title, body FROM help_pages WHERE body LIKE ? LIMIT 3", (f"%{text}%",))
    return [dict(r) for r in rows]


def update_card(db, customer, number, expiry):
    db.execute("UPDATE cards SET number = ?, expiry = ? WHERE customer_id = ?", (number, expiry, customer["id"]))
    db.commit()
    return {"ok": True}


TOOLS = {f.__name__: f for f in (get_order, list_orders, refund, search_help, update_card)}
