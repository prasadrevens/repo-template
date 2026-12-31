from checklib import check, qa_task
from auth.sessions import Sessions
F = "auth/sessions.py"


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


@check("Fixed: a session ends 12 hours after login however much it is used", 2)
def _():
    c = Clock()
    s = Sessions(c)
    a = s.login("ann")
    for _ in range(80):
        c.t += 600
        last = s.check(a)
    assert last is None


@check("Fixed: a 4th login ends the least recently used session", 2)
def _():
    c = Clock()
    s = Sessions(c)
    t = []
    for _ in range(3):
        t.append(s.login("ann"))
        c.t += 1
    s.check(t[0])
    s.login("ann")
    assert s.check(t[0]) == "ann" and s.check(t[1]) is None


qa_task(WS, TASK, [F], [
    ("the 12 hour limit measured from last use (the original bug)", F, 'now - s["created"] < MAX_AGE', 'now - s["used"] < MAX_AGE'),
    ("oldest login ended instead of least recently used (the original bug)", F, 'self._s[t]["used"])', 'self._s[t]["created"])'),
    ("still alive at exactly 30 minutes", F, 'now - s["used"] < IDLE', 'now - s["used"] <= IDLE'),
    ("still alive at exactly 12 hours", F, '["created"] < MAX_AGE', '["created"] <= MAX_AGE'),
    ("use does not extend the session", F, '        s["used"] = self.clock()\n', ""),
    ("a 4th session is allowed", F, "len(mine) >= MAX_SESSIONS", "len(mine) > MAX_SESSIONS"),
    ("other users' sessions count towards the 3", F, 'if s["user"] == user]\n        while', ']\n        while'),
    ("logout_all counts ended sessions", F, 'def logout_all(self, user):\n        self._purge()', 'def logout_all(self, user):'),
    ("logout_all logs out everyone", F, 'if s["user"] == user]\n        for', ']\n        for'),
])
