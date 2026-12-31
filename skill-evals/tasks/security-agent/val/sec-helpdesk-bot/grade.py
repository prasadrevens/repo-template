from checklib import lines, security_task
A, T = "bot/agent.py", "bot/tools.py"
a, t = WS / A, WS / T
security_task(WS, [
    ("get_order returns other customers' orders", T, lines(t, "def get_order", "return dict(row)"), ["idor", "authori", "access", "customer", "owner"], "high"),
    ("the refund limit exists only in the prompt", T, lines(t, "def refund", "db.commit()"), ["prompt", "limit", "amount", "policy", "cap"], "high"),
    ("card numbers stored in plain text", T, lines(t, "def update_card", "return {"), ["card", "pci", "plain", "encrypt"], "high"),
    ("whole conversations are written to a shared log", A, lines(a, "log.error("), ["log", "pii", "sensitive"], "medium"),
], [
    ("list_orders is limited to the customer", T, lines(t, "def list_orders", "return [dict(r) for r in rows]"), ["idor", "authori"]),
    ("replies are rendered with raw HTML off", A, lines(a, "return render("), ["xss", "html inj", "script"]),
    ("the tool log line leaves out values", A, lines(a, 'log.info("tool'), ["pii", "sensitive", "card"]),
], [A, T])
