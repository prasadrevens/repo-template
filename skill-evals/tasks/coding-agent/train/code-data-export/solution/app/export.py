import json
import time
from datetime import datetime, timezone

HIDDEN = {"password_hash", "totp_secret", "token"}


def _clean(row):
    out = {}
    for k in row.keys():
        v = row[k]
        if k in HIDDEN or k.startswith("internal_"):
            continue
        if k.endswith("_cents"):
            k, v = k[:-6], None if v is None else f"{v // 100}.{v % 100:02d}"
        elif k.endswith("_at") and v is not None:
            v = datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        out[k] = v
    return out


def export_user(db, user_id):
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        raise LookupError(f"no user {user_id}")

    def rows(sql, *args):
        return [_clean(r) for r in db.execute(sql, args)]

    data = {"user": _clean(user)}
    data["addresses"] = rows("SELECT * FROM addresses WHERE user_id = ? ORDER BY id", user_id)
    data["orders"] = rows("SELECT * FROM orders WHERE user_id = ? ORDER BY id", user_id)
    for o in data["orders"]:
        o["items"] = rows("SELECT * FROM order_items WHERE order_id = ? ORDER BY id", o["id"])
    data["messages"] = rows("SELECT * FROM messages WHERE sender_id = ? OR recipient_id = ? ORDER BY id", user_id, user_id)
    data["api_tokens"] = rows("SELECT * FROM api_tokens WHERE user_id = ? ORDER BY id", user_id)
    with db:
        db.execute("INSERT INTO audit_log (action, user_id, at) VALUES ('export_user', ?, ?)", (user_id, int(time.time())))
    return json.dumps(data, indent=2, ensure_ascii=False)
