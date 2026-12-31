import pytest

from shop.gateway import CardDeclined, Gateway
from shop.payments import charge_order


class Fake(Gateway):
    def __init__(self, error=None):
        self.error = error

    def create_charge(self, amount_cents, token, idempotency_key=None):
        if self.error:
            raise self.error
        return {"id": "ch_1"}


def order():
    return {"id": 7, "status": "new", "total_cents": 500, "card_token": "tok"}


def test_paid():
    o = order()
    assert charge_order(o, Fake(), sleep=lambda s: None) == "ch_1"
    assert o["status"] == "paid"


def test_declined():
    o = order()
    with pytest.raises(CardDeclined):
        charge_order(o, Fake(CardDeclined()), sleep=lambda s: None)
    assert o["status"] == "payment_failed"
