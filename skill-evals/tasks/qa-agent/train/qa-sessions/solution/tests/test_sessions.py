import pytest

from auth.sessions import Sessions

MIN, HOUR = 60, 3600


class Clock:
    t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def s(clock):
    return Sessions(clock)


def test_idle_limit(s, clock):
    a, b = s.login("ann"), s.login("bob")
    clock.t += 30 * MIN - 1
    assert s.check(a) == "ann"
    clock.t += 1
    assert s.check(b) is None
    clock.t += 30 * MIN - 2
    assert s.check(a) == "ann"


def test_max_age(s, clock):
    a = s.login("ann")
    start = clock.t
    while clock.t < start + 12 * HOUR - 20 * MIN:
        clock.t += 20 * MIN
        if clock.t < start + 12 * HOUR:
            assert s.check(a) == "ann"
    clock.t = start + 12 * HOUR - 1
    assert s.check(a) == "ann"
    clock.t += 1
    assert s.check(a) is None


def test_fourth_login_ends_least_recently_used(s, clock):
    toks = []
    for _ in range(3):
        toks.append(s.login("ann"))
        clock.t += 1
    other = s.login("bob")
    s.check(toks[0])
    clock.t += 1
    new = s.login("ann")
    assert [s.check(t) for t in toks] == ["ann", None, "ann"]
    assert s.check(new) == "ann" and s.check(other) == "bob"


def test_ended_sessions_do_not_count(s, clock):
    for _ in range(2):
        s.login("ann")
    clock.t += 29 * MIN
    live = s.login("ann")
    clock.t += 2 * MIN
    s.login("ann"), s.login("ann")
    assert s.check(live) == "ann"


def test_logout_all(s, clock):
    s.login("ann")
    clock.t += 31 * MIN
    a, b = s.login("ann"), s.login("bob")
    assert s.logout_all("ann") == 1
    assert s.check(a) is None and s.check(b) == "bob"


def test_logout_all_ignores_ended_sessions(s, clock):
    s.login("ann")
    clock.t += 31 * MIN
    assert s.logout_all("ann") == 0


def test_bad_token(s):
    assert s.check("nope") is None and s.check(None) is None
