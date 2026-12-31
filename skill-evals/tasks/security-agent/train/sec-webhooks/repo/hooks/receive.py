import hashlib
import hmac
import json
import logging
import os

log = logging.getLogger("hooks")
SECRET = os.environ.get("WEBHOOK_SECRET", "")


def verify(headers, body):
    stamp = headers.get("X-Timestamp", "")
    want = hmac.new(SECRET.encode(), f"{stamp}.".encode() + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(want, headers.get("X-Signature", ""))


def receive(headers, body, db):
    if not verify(headers, body):
        log.warning("bad signature from %s", headers.get("X-Forwarded-For"))
        return 401
    event = json.loads(body)
    if event["type"] == "payment.succeeded":
        db.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (event["amount"], event["account"]))
        db.commit()
    return 200
