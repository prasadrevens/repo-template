"""Discount rules.

- A coupon takes a percentage off the subtotal, or a fixed amount.
- A percentage discount is rounded down to a whole cent, in the shop's favour.
- A coupon needs a minimum subtotal. Exactly the minimum is enough.
- A coupon is valid from `starts` up to and including `ends` (dates).
- Members get 5% off what is left after the coupon, but never on gift cards.
- The total never drops below zero, and gift cards are never discounted.
"""


class CouponError(ValueError):
    pass


def subtotal(lines, gift=None):
    return sum(l["price"] * l["qty"] for l in lines if gift is None or l.get("gift", False) == gift)


def total(lines, coupon=None, member=False, today=None):
    goods = subtotal(lines, gift=False)
    gifts = subtotal(lines, gift=True)
    if coupon:
        if not coupon["starts"] <= today <= coupon["ends"]:
            raise CouponError("not valid today")
        if goods < coupon.get("minimum", 0):
            raise CouponError("below minimum")
        if "percent" in coupon:
            goods -= goods * coupon["percent"] // 100
        else:
            goods = max(0, goods - coupon["amount"])
    if member:
        goods -= goods * 5 // 100
    return goods + gifts
