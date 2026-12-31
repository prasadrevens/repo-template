SORTS = {"title": "title", "newest": "created_at DESC", "oldest": "created_at"}


def note_by_id(db, note_id):
    return db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()


def find_notes(db, org_id, text, sort, direction):
    order = f"{sort} {direction}" if "DESC" not in sort else sort
    like = "%" + text.replace("%", "") + "%"
    sql = f"SELECT id, title FROM notes WHERE org_id = ? AND body LIKE ? ORDER BY {order}"
    return [dict(r) for r in db.execute(sql, (org_id, like))]
