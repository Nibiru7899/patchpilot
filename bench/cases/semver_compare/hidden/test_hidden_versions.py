import pytest

from versions import compare, latest


def test_major_dominates():
    assert compare("10.0.0", "9.99.99") == 1
    assert compare("2.0.0-rc1", "1.99.0") == 1


def test_equal():
    assert compare("3.4.5", "3.4.5") == 0


def test_invalid():
    with pytest.raises(ValueError):
        compare("1.2", "1.2.0")


def test_latest_with_prereleases():
    assert latest(["2.0.0-beta", "1.11.3", "2.0.0-alpha", "1.2.10"]) == "2.0.0-beta"
    assert latest(["0.9.9", "0.10.0", "0.10.0-rc2"]) == "0.10.0"
