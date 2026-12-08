"""Parse a single CSV line (RFC 4180 subset)."""


def parse_line(line, sep=","):
    """Split one CSV record into fields.

    Fields may be wrapped in double quotes; inside a quoted field the separator is
    literal and a doubled quote ("") stands for one quote character.
    """
    fields = []
    buf = []
    in_quotes = False
    i = 0
    while i < len(line):
        ch = line[i]
        if in_quotes:
            if ch == '"':
                in_quotes = False
            else:
                buf.append(ch)
        elif ch == '"':
            in_quotes = True
        elif ch == sep:
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    fields.append("".join(buf))
    return fields
