import html
import secrets

from web.store import SORTS, find_notes, note_by_id


def list_notes(db, user, args):
    sort = SORTS.get(args.get("sort"), "created_at")
    return find_notes(db, user["org_id"], args.get("q", ""), sort, args.get("dir", "asc"))


def read_note(db, user, note_id):
    note = note_by_id(db, note_id)
    if note is None or note["org_id"] != user["org_id"]:
        return {"error": "not found"}, 404
    return dict(note), 200


def update_note(db, user, note_id, form):
    note = note_by_id(db, note_id)
    if note is None:
        return {"error": "not found"}, 404
    db.execute("UPDATE notes SET body = ? WHERE id = ?", (form["body"], note_id))
    db.commit()
    return {"ok": True}, 200


def share_note(db, user, note_id):
    note, status = read_note(db, user, note_id)
    if status != 200:
        return note, status
    token = secrets.token_urlsafe(24)
    db.execute("INSERT INTO shares (token, note_id) VALUES (?, ?)", (token, note_id))
    db.commit()
    return {"url": f"/s/{token}"}, 200


def shared_page(db, token):
    row = db.execute("SELECT n.title, n.body FROM shares s JOIN notes n ON n.id = s.note_id WHERE s.token = ?", (token,)).fetchone()
    if row is None:
        return "not found", 404
    return f"<h1>{html.escape(row['title'])}</h1><div>{row['body']}</div>", 200


def update_profile(db, user, form):
    fields = {k: v for k, v in form.items() if k != "id"}
    allowed = [c[1] for c in db.execute("PRAGMA table_info(users)")]
    names = [k for k in fields if k in allowed]
    sets = ", ".join(f"{k} = ?" for k in names)
    db.execute(f"UPDATE users SET {sets} WHERE id = ?", (*[fields[k] for k in names], user["id"]))
    db.commit()
    return {"ok": True}, 200
