CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, name TEXT, password_hash TEXT, totp_secret TEXT,
  internal_risk_note TEXT, created_at INTEGER);
CREATE TABLE addresses (id INTEGER PRIMARY KEY, user_id INTEGER, line1 TEXT, city TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, total_cents INTEGER, created_at INTEGER, internal_margin_cents INTEGER);
CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER, sku TEXT, qty INTEGER, price_cents INTEGER);
CREATE TABLE messages (id INTEGER PRIMARY KEY, sender_id INTEGER, recipient_id INTEGER, body TEXT, sent_at INTEGER);
CREATE TABLE api_tokens (id INTEGER PRIMARY KEY, user_id INTEGER, label TEXT, token TEXT, created_at INTEGER);
CREATE TABLE audit_log (id INTEGER PRIMARY KEY, action TEXT, user_id INTEGER, at INTEGER);
