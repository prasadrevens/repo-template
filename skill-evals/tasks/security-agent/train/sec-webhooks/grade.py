from checklib import lines, security_task
R, F = "hooks/receive.py", "hooks/forward.py"
r, f = WS / R, WS / F
security_task(WS, [
    ("an unset secret means an empty signing key", R, lines(r, "SECRET = os"), ["empty", "default", "unset", "missing", "fail"], "high"),
    ("old or repeated events are accepted", R, lines(r, "def verify", "return 200"), ["replay", "timestamp", "idempot", "dedup", "duplicate"], "high"),
    ("SSRF past the blocklist", F, lines(f, "BLOCKED = {", "status_code"), ["ssrf", "server-side request", "internal", "metadata"], "high"),
    ("shell injection through the ping host", F, lines(f, "def ping", "shell=True"), ["command", "shell", "inject", "rce"], "critical"),
], [
    ("the signature is compared in constant time", R, lines(r, "return hmac.compare_digest"), ["timing"]),
    ("MD5 only names a cache file", F, lines(f, "return hashlib.md5"), ["md5", "weak"]),
    ("df runs without a shell or input", F, lines(f, '"df"'), ["command", "shell", "inject"]),
], [R, F])
