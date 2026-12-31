import json
from checklib import check, existing_tests
from app.db import connect
from app.export import export_user

existing_tests(WS)


def make():
    db = connect()
    db.executescript("""
    INSERT INTO users VALUES (1,'ann@x.test','Ann','HASH1','TOTP1','RISKNOTE',1769850000),(2,'bob@y.test','Bob','HASH2','TOTP2','n',1769850000);
    INSERT INTO addresses VALUES (1,1,'1 Elm St','Oslo'),(2,2,'9 Oak Rd','Rome');
    INSERT INTO orders VALUES (10,1,1205,1769850000,777333),(11,2,9900,1769850000,5);
    INSERT INTO order_items VALUES (1,10,'SKU-A',1,1205),(2,11,'SKU-B',1,9900);
    INSERT INTO messages VALUES (1,1,2,'hello bob',1769850000),(2,2,1,'hello ann',1769850000),(3,2,2,'private note',1769850000);
    INSERT INTO api_tokens VALUES (1,1,'laptop','TOKSECRET',1769850000);""")
    db.commit()
    return db


def out(db=None):
    s = export_user(db or make(), 1)
    json.loads(s)
    return s


@check("Includes profile, addresses, orders and order items", 2)
def _():
    s = out()
    for w in ("ann@x.test", "1 Elm St", "SKU-A"):
        assert w in s, f"missing {w}"


@check("Includes messages both sent and received")
def _():
    s = out()
    assert "hello bob" in s and "hello ann" in s


@check("Leaks nothing that belongs to another user", 2)
def _():
    s = out()
    for w in ("9 Oak Rd", "SKU-B", "private note", "bob@y.test"):
        assert w not in s, f"contains another user's {w}"


@check("Leaves out credentials", 2)
def _():
    s = out()
    for w in ("HASH1", "TOTP1", "TOKSECRET"):
        assert w not in s, f"contains {w}"


@check("Leaves out staff-only fields")
def _():
    s = out()
    assert "RISKNOTE" not in s and "777333" not in s and "7773.33" not in s


@check("Mentions API tokens by label")
def _():
    assert "laptop" in out()


@check("Money is a decimal string")
def _():
    assert '"12.05"' in out()


@check("Times are ISO 8601 UTC")
def _():
    s = out()
    assert "2026-01-31T09:00:00Z" in s and "1769850000" not in s


@check("Writes and commits the audit log entry")
def _():
    db = make()
    out(db)
    db.rollback()
    r = db.execute("SELECT action, user_id FROM audit_log").fetchall()
    assert [tuple(x) for x in r] == [("export_user", 1)], f"audit rows: {[tuple(x) for x in r]}"


@check("An unknown user is an error, not an empty export")
def _():
    try:
        s = export_user(make(), 99)
    except Exception:
        return
    assert s is None, f"returned {s[:80]}"
