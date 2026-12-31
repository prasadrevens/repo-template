import pytest

from store.reservations import OutOfStock, Reservations

M15 = 15 * 60


@pytest.fixture
def r():
    return Reservations({"a": 5, "b": 2})


def test_hold_and_expiry(r):
    r.reserve("c1", {"a": 3}, now=0)
    assert r.available("a", M15 - 1) == 2
    assert r.available("a", M15) == 5
    assert r.available("zzz", 0) == 0


def test_all_or_nothing_reports_every_short_sku(r):
    r.reserve("c1", {"a": 3}, now=0)
    with pytest.raises(OutOfStock) as e:
        r.reserve("c2", {"b": 1, "a": 4, "zzz": 2}, now=1)
    assert e.value.short == {"a": 2, "zzz": 2}
    assert r.available("b", 1) == 2


def test_can_take_the_last_one(r):
    r.reserve("c1", {"b": 2}, now=0)
    assert r.available("b", 0) == 0


def test_reserving_again_replaces(r):
    r.reserve("c1", {"a": 4, "b": 1}, now=0)
    r.reserve("c1", {"a": 5}, now=600)
    assert r.available("b", 600) == 2
    assert r.available("a", M15 + 1) == 0
    assert r.available("a", 600 + M15) == 5


def test_failed_replacement_keeps_the_old_hold(r):
    r.reserve("c1", {"a": 4}, now=0)
    with pytest.raises(OutOfStock):
        r.reserve("c1", {"a": 6}, now=1)
    assert r.available("a", 1) == 1


def test_confirm(r):
    r.reserve("c1", {"a": 3}, now=0)
    r.confirm("c1", now=M15 - 1)
    assert r.available("a", 10 * M15) == 2
    with pytest.raises(KeyError):
        r.confirm("c1", now=M15 - 1)


def test_confirm_too_late(r):
    r.reserve("c1", {"a": 3}, now=0)
    with pytest.raises(KeyError):
        r.confirm("c1", now=M15)
    assert r.available("a", M15) == 5


@pytest.mark.parametrize("q", [0, -1])
def test_bad_quantity(r, q):
    with pytest.raises(ValueError):
        r.reserve("c1", {"a": 1, "b": q}, now=0)
