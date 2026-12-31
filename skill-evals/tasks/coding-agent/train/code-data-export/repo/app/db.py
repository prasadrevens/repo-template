import sqlite3
from pathlib import Path


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript((Path(__file__).parent / "schema.sql").read_text())
    return db
