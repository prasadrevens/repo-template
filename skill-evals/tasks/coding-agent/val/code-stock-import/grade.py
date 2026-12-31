import io, os, tempfile
from checklib import check, existing_tests
from stock.db import connect
from stock.importer import import_stock

existing_tests(WS)
H = "delivery_id,sku,qty\n"


def go(db, body):
    return import_stock(db, io.StringIO(H + body))


def levels(db):
    return dict(db.execute("SELECT sku, qty FROM stock_levels WHERE qty != 0"))


@check("Running the same file twice counts it once", 3)
def _():
    db = connect()
    go(db, "D1,A,2\nD2,B,3\n"), go(db, "D1,A,2\nD2,B,3\n")
    assert levels(db) == {"A": 2, "B": 3}, levels(db)


@check("A repeated delivery next to a new one is skipped")
def _():
    db = connect()
    go(db, "D1,A,2\n")
    r = go(db, "D1,A,2\nD2,A,5\n")
    assert levels(db) == {"A": 7} and r["skipped"] == ["D1"] and r["imported"] == ["D2"], (levels(db), r)


@check("Several lines for one sku in one delivery all count", 2)
def _():
    db = connect()
    go(db, "D1,A,2\nD1,A,2\n")
    assert levels(db) == {"A": 4}, levels(db)


@check("A bad line holds back its whole delivery only", 2)
def _():
    db = connect()
    r = go(db, "D1,A,2\nD2,B,3\nD1,C,oops\nD3,E,1\n")
    assert levels(db) == {"B": 3, "E": 1} and r["imported"] == ["D2", "D3"], (levels(db), r)


@check("A held-back delivery can be sent again once fixed", 2)
def _():
    db = connect()
    go(db, "D1,A,2\nD1,C,oops\n"), go(db, "D1,A,2\nD1,C,1\n")
    assert levels(db) == {"A": 2, "C": 1}, levels(db)


@check("Errors name the line in the file")
def _():
    r = go(connect(), "D1,A,2\nD2,B,x\n")
    assert len(r["errors"]) == 1 and "3" in r["errors"][0], r


@check("Rejects zero, negative and fractional quantities")
def _():
    db = connect()
    go(db, "D1,A,0\nD2,A,-4\nD3,A,1.5\n")
    assert levels(db) == {}, levels(db)


@check("Treats ' a1 ' and 'A1' as one sku")
def _():
    db = connect()
    go(db, "D1, a1 ,2\nD2,A1,3\n")
    assert levels(db) == {"A1": 5}, levels(db)


@check("The result survives closing the database")
def _():
    p = os.path.join(tempfile.mkdtemp(), "s.db")
    db = connect(p)
    go(db, "D1,A,2\n")
    db.close()
    db = connect(p)
    go(db, "D1,A,2\n")
    assert levels(db) == {"A": 2}, levels(db)
