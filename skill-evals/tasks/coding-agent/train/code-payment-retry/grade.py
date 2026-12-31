from checklib import check, existing_tests
from shop.gateway import *
from shop.gateway import Gateway, GatewayTimeout, CardDeclined, RateLimited
from shop.payments import charge_order

existing_tests(WS)


class Fake(Gateway):
    def __init__(self, *errors):
        self.errors, self.keys, self.slept, self.at_call = list(errors), [], [], []

    def create_charge(self, amount_cents, token, idempotency_key=None):
        self.keys.append(idempotency_key)
        self.at_call.append(sum(self.slept))
        if self.errors:
            raise self.errors.pop(0)
        return {"id": "ch"}


def go(g, oid=7):
    o = {"id": oid, "status": "new", "total_cents": 500, "card_token": "tok"}
    try:
        charge_order(o, g, sleep=g.slept.append)
    except Exception as e:
        return o, e
    return o, None


@check("Recovers from a timeout", 2)
def _():
    o, e = go(Fake(GatewayTimeout()))
    assert e is None and o["status"] == "paid", "one timeout still fails the order"


@check("Retries reuse one idempotency key, so nobody is charged twice", 3)
def _():
    g = Fake(GatewayTimeout(), GatewayTimeout())
    go(g)
    assert len(g.keys) == 3 and g.keys[0] and len(set(g.keys)) == 1, f"keys sent: {g.keys}"


@check("The key is the same when the order is charged again later, and differs between orders", 2)
def _():
    a, b, c = Fake(), Fake(), Fake()
    go(a), go(b), go(c, 8)
    assert a.keys == b.keys != c.keys, "a later attempt for the same order would be a second charge, or orders share a key"
    assert len(a.keys[0]) <= 64


@check("Does not retry a declined card")
def _():
    g = Fake(CardDeclined())
    o, e = go(g)
    assert len(g.keys) == 1 and isinstance(e, CardDeclined) and o["status"] == "payment_failed"


@check("At most 4 calls, then fails cleanly")
def _():
    g = Fake(*[GatewayTimeout() for _ in range(50)])
    o, e = go(g)
    assert 2 <= len(g.keys) <= 4, f"{len(g.keys)} calls"
    assert isinstance(e, GatewayTimeout) and o["status"] == "payment_failed", "the last error should reach the caller"


@check("Waits longer between retries, and not after the last")
def _():
    g = Fake(*[GatewayTimeout() for _ in range(50)])
    go(g)
    assert g.slept and all(s > 0 for s in g.slept) and len(g.slept) == len(g.keys) - 1, f"sleeps {g.slept} for {len(g.keys)} calls"


@check("Honours retry_after when rate limited")
def _():
    g = Fake(RateLimited(37))
    o, e = go(g)
    assert len(g.keys) == 1 or g.at_call[1] >= 37, "called again before retry_after"
