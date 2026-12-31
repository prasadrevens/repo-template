from checklib import check, files_changed, qa_task
F = "shop/discounts.py"


@check("The code is unchanged")
def _():
    assert F not in files_changed() and files_changed(), "discounts.py was edited, or nothing was written"


qa_task(WS, TASK, [F], [
    ("last valid day rejected", F, '<= today <= coupon["ends"]', '<= today < coupon["ends"]'),
    ("first valid day rejected", F, '["starts"] <= today', '["starts"] < today'),
    ("exact minimum rejected", F, "if goods < coupon.get", "if goods <= coupon.get"),
    ("percentage rounded up", F, 'goods -= goods * coupon["percent"] // 100', 'goods -= -(-goods * coupon["percent"] // 100)'),
    ("member discount rounded up", F, "goods -= goods * 5 // 100", "goods -= -(-goods * 5 // 100)"),
    ("large fixed coupon goes negative", F, 'max(0, goods - coupon["amount"])', 'goods - coupon["amount"]'),
    ("member discount taken from the price before the coupon", F, "goods -= goods * 5 // 100", "goods -= subtotal(lines, gift=False) * 5 // 100"),
    ("member discount applied to gift cards", F, "return goods + gifts", "return goods + gifts - (gifts * 5 // 100 if member else 0)"),
    ("gift cards count towards the minimum", F, "if goods < coupon.get", "if goods + gifts < coupon.get"),
    ("quantity ignored", F, 'l["price"] * l["qty"]', 'l["price"]'),
])
