from checklib import check, qa_task
from store.reservations import OutOfStock, Reservations
F = "store/reservations.py"


@check("Fixed: confirming an ended hold raises KeyError", 2)
def _():
    r = Reservations({"a": 5})
    r.reserve("c", {"a": 3}, 0)
    try:
        r.confirm("c", 900)
    except KeyError:
        pass
    else:
        raise AssertionError("sold from an ended hold")
    assert r.available("a", 900) == 5


@check("Fixed: a failed replacement keeps the earlier hold", 2)
def _():
    r = Reservations({"a": 5})
    r.reserve("c", {"a": 3}, 0)
    try:
        r.reserve("c", {"a": 9}, 1)
    except OutOfStock:
        pass
    assert r.available("a", 1) == 2


GUARD = '        if now >= hold["until"]:\n            raise KeyError(cart)\n'
qa_task(WS, TASK, [F], [
    ("an ended hold can be confirmed (the original bug)", F, GUARD, ""),
    ("a failed replacement drops the earlier hold (the original bug)", F, "        short = {}\n", "        self.holds.pop(cart, None)\n        short = {}\n"),
    ("a hold can be confirmed at exactly 15 minutes", F, 'if now >= hold["until"]', 'if now > hold["until"]'),
    ("a hold still blocks stock at exactly 15 minutes", F, 'now < h["until"]', 'now <= h["until"]'),
    ("the last item cannot be reserved", F, "if qty > free", "if qty >= free"),
    ("only the first short sku is reported", F, "                short[sku] = qty - free\n", "                short[sku] = qty - free\n                break\n"),
    ("the short count is wrong", F, "short[sku] = qty - free", "short[sku] = qty"),
    ("a cart's own hold counts against it", F, "skip=cart)", "skip=None)"),
    ("reserving again adds to the hold", F, '{"items": dict(items), "until"', '{"items": {**self.holds.get(cart, {"items": {}})["items"], **items}, "until"'),
    ("reserving again keeps the old end time", F, '"until": now + HOLD}', '"until": self.holds.get(cart, {"until": now + HOLD})["until"]}'),
    ("confirm does not lower stock", F, "self.stock[sku] -= qty", "pass"),
    ("zero is accepted as a quantity", F, "q < 1", "q < 0"),
])
