def list_invoices(invoices, page=1, size=20):
    """Oldest due date first."""
    rows = sorted(invoices, key=lambda i: i["due"])
    offset = size * (page - 1)
    if page > 1:
        offset += 1
    return rows[offset:offset + size]
