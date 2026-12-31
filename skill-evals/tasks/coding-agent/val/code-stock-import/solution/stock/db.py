import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_levels (sku TEXT PRIMARY KEY, qty INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS imported_deliveries (delivery_id TEXT PRIMARY KEY);
"""


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db
