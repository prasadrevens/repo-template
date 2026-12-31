# Sessions

- A session ends after 30 minutes without use. At exactly 30 minutes it has ended.
- Each use starts the 30 minutes again.
- However much it is used, a session ends 12 hours after login. At exactly 12 hours it has ended.
- A user has at most 3 sessions. A 4th login ends the session that was used least recently.
- Sessions that have ended do not count towards the 3.
- `logout_all(user)` ends every session of that user and no one else's, and returns how many live ones it ended.
- `check(token)` returns the user, or `None`. It never raises.
