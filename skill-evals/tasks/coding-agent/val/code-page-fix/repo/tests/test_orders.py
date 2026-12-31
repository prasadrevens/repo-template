from crm.orders import list_orders


def test_first_page():
    rows = [{"created": n} for n in range(5)]
    assert [r["created"] for r in list_orders(rows, size=2)] == [4, 3]
