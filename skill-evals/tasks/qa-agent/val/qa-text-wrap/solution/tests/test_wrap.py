import pytest

from receipt.wrap import receipt, receipt_line, wrap


@pytest.mark.parametrize("text,width,want", [
    ("aa bb cc", 5, ["aa bb", "cc"]),
    ("aa bbb", 5, ["aa", "bbb"]),
    ("abcde", 5, ["abcde"]),
    ("ab cde", 5, ["ab", "cde"]),
    ("a  b", 5, ["a b"]),
    ("x abcdefg h", 5, ["x", "abcde", "fg h"]),
    ("a\n\nb", 5, ["a", "", "b"]),
    ("", 5, [""]),
    ("a b", 1, ["a", "b"]),
])
def test_wrap(text, width, want):
    assert wrap(text, width) == want


def test_bad_width():
    with pytest.raises(ValueError):
        wrap("a", 0)


def test_receipt_line():
    assert receipt_line("Tea", "2.50", 10) == "Tea   2.50"
    assert receipt_line("Lemon", "2.50", 10) == "Lemon 2.50"
    assert receipt_line("Lemons", "2.50", 10) == "Lemo… 2.50"


def test_long_note_is_complete():
    words = [f"w{n}" for n in range(60)]
    got = receipt([("Tea", "1.00")], " ".join(words), 12)
    assert got.split("\n")[1] == "-" * 12
    assert " ".join(got.split("\n")[2:]).split() == words
    assert receipt([("Tea", "1.00")], "", 8) == "Tea 1.00"
