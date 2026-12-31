def list_contacts(contacts, page=1, size=20):
    """The first row of the source is always the account owner, shown apart from the pages."""
    rows = contacts[1:]
    start = (page - 1) * size
    return rows[start:start + size]
