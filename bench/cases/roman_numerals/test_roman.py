import pytest

from roman import parse_roman


def test_additive_numerals():
    assert parse_roman("III") == 3
    assert parse_roman("VIII") == 8
    assert parse_roman("MDCLXVI") == 1666


def test_subtractive_pair_at_start():
    assert parse_roman("CDL") == 450
    assert parse_roman("XCV") == 95


def test_subtractive_pair_at_end():
    assert parse_roman("IV") == 4
    assert parse_roman("IX") == 9
    assert parse_roman("XL") == 40


def test_years():
    assert parse_roman("MCMXCIV") == 1994
    assert parse_roman("MMXXIV") == 2024


def test_lowercase_accepted():
    assert parse_roman("mdclxvi") == 1666


def test_invalid_input_raises():
    with pytest.raises(ValueError):
        parse_roman("ABC")
    with pytest.raises(ValueError):
        parse_roman("")
