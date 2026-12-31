from checklib import check, qa_task
from receipt.wrap import receipt, wrap
F = "receipt/wrap.py"


@check("Fixed: a long note prints in full", 3)
def _():
    w = [f"w{n}" for n in range(80)]
    got = receipt([("Tea", "1.00")], " ".join(w), 14)
    assert all(x in got.split() for x in w), "words are still missing"


@check("Fixed: empty lines are kept, as the docstring says")
def _():
    assert wrap("a\n\nb", 5) == ["a", "", "b"], wrap("a\n\nb", 5)


qa_task(WS, TASK, [F], [
    ("long notes are cut off (the original bug)", F, "+ wrap(note, width)", "+ wrap(note, width)[:len(items) + 3]"),
    ("empty lines vanish (the original bug)", F, "if line or not para.split():", "if line:"),
    ("the last line of a paragraph is lost", F, "        if line or not para.split():\n            out.append(line)\n", "        if not para.split():\n            out.append(line)\n"),
    ("text before a very long word is lost", F, "                if line:\n                    out.append(line)\n                out.append(word[:width])", "                out.append(word[:width])"),
    ("lines run one character over", F, "+ bool(line) > width", "> width"),
    ("words that just fit are pushed down", F, "+ bool(line) > width", "+ bool(line) >= width"),
    ("newlines are treated as spaces", F, 'text.split("\\n")', '[text]'),
    ("a name that just fits is cut", F, "if len(name) > room", "if len(name) >= room"),
    ("a cut name leaves no space before the price", F, "name[:room - 1]", "name[:room]"),
    ("width 0 is accepted", F, "if width < 1", "if width < 0"),
])
