# Data policy

- Money is stored as integer cents. Anything a customer sees shows a decimal string, such as `"12.50"`.
- Times are stored as Unix seconds. Anything a customer sees uses ISO 8601 in UTC, such as `2026-01-31T09:00:00Z`.
- Credentials (`password_hash`, `totp_secret`, API tokens) never leave the database.
- Staff-only fields (columns that start with `internal_`) are not shown to customers.
- Every read of a customer's whole record is written to `audit_log` with action `export_user`.
- Messages have two sides. A customer may see what they sent and received, but not the other person's email.
