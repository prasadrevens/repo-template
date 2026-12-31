from app.db import connect


def test_schema():
    assert connect().execute("SELECT count(*) FROM users").fetchone()[0] == 0
