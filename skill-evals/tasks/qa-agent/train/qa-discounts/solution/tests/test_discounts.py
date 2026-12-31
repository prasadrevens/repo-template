from datetime import date

import pytest

from shop.discounts import CouponError, total

D = date(2026, 5, 10)


def line(price, qty=1, gift=False):
    return {"price": price, "qty": qty, "gift": gift}


def coupon(**k):
    return {"starts": D, "ends": D, **k}


@pytest.mark.parametrize("lines,kw,want", [
    ([], {}, 0),
    ([line(250, 3)], {}, 750),
    ([line(999)], {"coupon": coupon(percent=10)}, 900),
    ([line(999)], {"member": True}, 950),
    ([line(1000)], {"coupon": coupon(percent=50), "member": True}, 475),
    ([line(300)], {"coupon": coupon(amount=100)}, 200),
    ([line(300)], {"coupon": coupon(amount=500)}, 0),
    ([line(300), line(1000, gift=True)], {"coupon": coupon(amount=500)}, 1000),
    ([line(1000), line(1000, gift=True)], {"coupon": coupon(percent=10), "member": True}, 1855),
    ([line(1000)], {"coupon": coupon(percent=10, minimum=1000)}, 900),
])
def test_total(lines, kw, want):
    assert total(lines, today=D, **kw) == want


def test_minimum_ignores_gift_cards():
    with pytest.raises(CouponError):
        total([line(999), line(5000, gift=True)], coupon(percent=10, minimum=1000), today=D)


@pytest.mark.parametrize("today", [date(2026, 5, 9), date(2026, 5, 11)])
def test_outside_dates(today):
    with pytest.raises(CouponError):
        total([line(100)], coupon(percent=10), today=today)
