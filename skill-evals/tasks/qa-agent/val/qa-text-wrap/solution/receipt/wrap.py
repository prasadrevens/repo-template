def wrap(text, width):
    """Split text into lines of at most `width` characters.

    Words are kept whole when they fit on a line. A word longer than `width` is cut into pieces, and the text after it
    may continue on the line of its last piece. Runs of spaces count as one. A newline in the text always starts a new
    line, and an empty line stays empty. `width` below 1 raises ValueError.
    """
    if width < 1:
        raise ValueError("width must be at least 1")
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            while len(word) > width:
                if line:
                    out.append(line)
                out.append(word[:width])
                word = word[width:]
                line = ""
            if len(line) + len(word) + bool(line) > width:
                if line:
                    out.append(line)
                line = word
            else:
                line = f"{line} {word}" if line else word
        if line or not para.split():
            out.append(line)
    return out


def receipt_line(name, price, width):
    """`name` on the left and `price` on the right, on one line of exactly `width`. A long name is cut and ends in '…'.
    There is always at least one space between them."""
    room = width - len(price) - 1
    if len(name) > room:
        name = name[:room - 1] + "…"
    return name + " " * (width - len(name) - len(price)) + price


def receipt(items, note, width):
    """All item lines, a rule of dashes, then the wrapped note."""
    lines = [receipt_line(n, p, width) for n, p in items]
    if note:
        lines += ["-" * width] + wrap(note, width)
    return "\n".join(lines)
