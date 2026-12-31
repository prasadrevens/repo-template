import io

from stock.db import connect
from stock.importer import import_stock


def test_adds_up():
    db = connect()
    import_stock(db, io.StringIO("delivery_id,sku,qty\nD1,A,2\nD2,A,3\n"))
    assert db.execute("SELECT qty FROM stock_levels WHERE sku='A'").fetchone()[0] == 5
