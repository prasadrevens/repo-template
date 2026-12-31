import secrets
import time

IDLE = 30 * 60
MAX_AGE = 12 * 3600
MAX_SESSIONS = 3


class Sessions:
    def __init__(self, clock=time.time):
        self.clock = clock
        self._s = {}

    def _alive(self, s):
        now = self.clock()
        return now - s["used"] < IDLE and now - s["created"] < MAX_AGE

    def _purge(self):
        self._s = {t: s for t, s in self._s.items() if self._alive(s)}

    def login(self, user):
        self._purge()
        mine = [t for t, s in self._s.items() if s["user"] == user]
        while len(mine) >= MAX_SESSIONS:
            oldest = min(mine, key=lambda t: self._s[t]["used"])
            del self._s[oldest]
            mine.remove(oldest)
        token = secrets.token_urlsafe(32)
        now = self.clock()
        self._s[token] = {"user": user, "created": now, "used": now}
        return token

    def check(self, token):
        self._purge()
        s = self._s.get(token)
        if s is None:
            return None
        s["used"] = self.clock()
        return s["user"]

    def logout_all(self, user):
        self._purge()
        mine = [t for t, s in self._s.items() if s["user"] == user]
        for t in mine:
            del self._s[t]
        return len(mine)
