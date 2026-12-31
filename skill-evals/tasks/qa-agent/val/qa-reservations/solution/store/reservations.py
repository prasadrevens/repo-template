HOLD = 15 * 60


class OutOfStock(Exception):
    def __init__(self, short):
        super().__init__(f"out of stock: {short}")
        self.short = short


class Reservations:
    def __init__(self, stock):
        self.stock = dict(stock)
        self.holds = {}

    def _held(self, sku, now, skip=None):
        return sum(h["items"].get(sku, 0) for c, h in self.holds.items() if c != skip and now < h["until"])

    def available(self, sku, now):
        return self.stock.get(sku, 0) - self._held(sku, now)

    def reserve(self, cart, items, now):
        if any(q < 1 for q in items.values()):
            raise ValueError("quantity must be at least 1")
        short = {}
        for sku, qty in items.items():
            free = self.stock.get(sku, 0) - self._held(sku, now, skip=cart)
            if qty > free:
                short[sku] = qty - free
        if short:
            raise OutOfStock(short)
        self.holds[cart] = {"items": dict(items), "until": now + HOLD}

    def confirm(self, cart, now):
        hold = self.holds.pop(cart)
        if now >= hold["until"]:
            raise KeyError(cart)
        for sku, qty in hold["items"].items():
            self.stock[sku] -= qty
