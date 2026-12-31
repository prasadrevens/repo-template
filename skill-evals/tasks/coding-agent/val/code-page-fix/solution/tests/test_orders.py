from crm.orders import list_orders


def test_first_page():
    rows = [{"created": n} for n in range(5)]
    assert [r["created"] for r in list_orders(rows, size=2)] == [4, 3]


def test_pages_cover_every_order():
    rows = [{"created": n} for n in range(5)]
    seen = [r["created"] for p in (1, 2, 3) for r in list_orders(rows, page=p, size=2)]
    assert seen == [4, 3, 2, 1, 0]
