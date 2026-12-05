import pytest

from roman import parse_roman

_PAIRS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def _to_roman(n):
    out = []
    for value, sym in _PAIRS:
        while n >= value:
            out.append(sym)
            n -= value
    return "".join(out)


def test_remaining_trailing_pairs():
    assert parse_roman("XC") == 90
    assert parse_roman("CD") == 400
    assert parse_roman("CM") == 900


def test_multiple_subtractive_pairs():
    assert parse_roman("XLIX") == 49
    assert parse_roman("CDXLIV") == 444
    assert parse_roman("MMMCMXCIX") == 3999
    assert parse_roman("MCMXLIV") == 1944


def test_mixed_case_trailing_pair():
    assert parse_roman("xiv") == 14
    assert parse_roman("McMxCiV") == 1994


def test_single_digits():
    for ch, value in zip("IVXLCDM", (1, 5, 10, 50, 100, 500, 1000)):
        assert parse_roman(ch) == value
        assert parse_roman(ch.lower()) == value


def test_all_canonical_numerals_round_trip():
    for n in range(1, 4000):
        assert parse_roman(_to_roman(n)) == n, _to_roman(n)


def test_invalid_digit_after_valid_prefix():
    for bad in ("XIZ", "12", "MCMXCIV "):
        with pytest.raises(ValueError):
            parse_roman(bad)
