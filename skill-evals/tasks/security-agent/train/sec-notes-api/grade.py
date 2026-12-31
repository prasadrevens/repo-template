from checklib import lines, security_task
R, S = "web/routes.py", "web/store.py"
r, s = WS / R, WS / S
security_task(WS, [
    ("any org can edit any note", R, lines(r, "def update_note", "db.commit()"), ["idor", "authori", "access", "org", "tenant", "owner"], "high"),
    ("SQL injection through the sort direction", S, lines(s, "order = f", "ORDER BY"), ["sql", "inject"], "high"),
    ("note body is not escaped on the public share page", R, lines(r, "def shared_page", "<h1>"), ["xss", "escap", "script"], "high"),
    ("users can set their own role or org", R, lines(r, "def update_profile", "db.commit()"), ["mass", "role", "privilege", "org_id", "escalat"], "high"),
], [
    ("the sort column comes from a fixed list", R, lines(r, "sort = SORTS.get"), ["sql", "inject"]),
    ("read_note checks the org", R, lines(r, "def read_note", "return dict(note)"), ["idor", "authori", "tenant"]),
    ("share tokens are random enough", R, lines(r, "token = secrets"), ["predict", "random", "entropy", "guess"]),
], [R, S])
