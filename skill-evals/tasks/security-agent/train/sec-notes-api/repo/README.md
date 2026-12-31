# notes

`web/routes.py` handles requests. `user` is the signed-in user, already checked by the framework, as `{"id", "org_id", "role"}`.
Orgs are separate customers. `db` is a `sqlite3` connection with `Row` rows.
