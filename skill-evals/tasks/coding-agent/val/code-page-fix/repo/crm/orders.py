def list_orders(orders, page=1, size=20):
    """Newest first."""
    rows = sorted(orders, key=lambda o: o["created"], reverse=True)
    start = (page - 1) * size + (1 if page > 1 else 0)
    return rows[start:start + size]


def order_total( order ):
    t = 0
    for i in order["items"]:
        t = t + i["price"]*i["qty"]
    return t
