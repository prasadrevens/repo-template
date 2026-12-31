CREATE TABLE users (id INTEGER PRIMARY KEY, org_id INTEGER, email TEXT, name TEXT, role TEXT DEFAULT 'member');
CREATE TABLE notes (id INTEGER PRIMARY KEY, org_id INTEGER, title TEXT, body TEXT, created_at INTEGER);
CREATE TABLE shares (token TEXT PRIMARY KEY, note_id INTEGER);
