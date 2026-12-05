"""Roman numeral parsing."""

VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def parse_roman(s):
    """Convert a Roman numeral string (case-insensitive) to an int."""
    if not s:
        raise ValueError("empty numeral")
    s = s.upper()
    for ch in s:
        if ch not in VALUES:
            raise ValueError(f"invalid roman digit: {ch!r}")

    total = 0
    for i, ch in enumerate(s):
        value = VALUES[ch]
        # A smaller digit before a larger one is subtracted (IV, XC, CM, ...).
        if i < len(s) - 2 and VALUES[s[i + 1]] > value:
            total -= value
        else:
            total += value
    return total
