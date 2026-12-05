from search import binary_search

DATA = [1, 3, 5, 7, 9, 11]


def test_finds_middle_element():
    assert binary_search(DATA, 7) == 3


def test_finds_first_and_last():
    assert binary_search(DATA, 1) == 0
    assert binary_search(DATA, 11) == 5


def test_missing_value_between_elements():
    assert binary_search(DATA, 4) == -1


def test_value_smaller_than_all():
    assert binary_search(DATA, 0) == -1


def test_value_larger_than_all():
    assert binary_search(DATA, 12) == -1


def test_empty_list():
    assert binary_search([], 3) == -1
