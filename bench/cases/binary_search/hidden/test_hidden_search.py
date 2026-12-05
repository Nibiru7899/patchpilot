from search import binary_search


class StrictSeq:
    """Sorted sequence that records any out-of-range index access."""

    def __init__(self, items):
        self._items = list(items)
        self.bad_reads = []

    def __len__(self):
        return len(self._items)

    def __getitem__(self, i):
        if not -len(self._items) <= i < len(self._items):
            self.bad_reads.append(i)
        return self._items[i]


def test_single_element_list():
    assert binary_search([5], 5) == 0
    assert binary_search([5], 4) == -1
    assert binary_search([5], 6) == -1


def test_two_element_list_target_above_max():
    assert binary_search([2, 4], 5) == -1
    assert binary_search([2, 4], 4) == 1


def test_every_length_every_position():
    for n in range(0, 17):
        a = list(range(0, 2 * n, 2))
        for i, v in enumerate(a):
            assert binary_search(a, v) == i
        for v in range(-1, 2 * n + 2, 2):
            assert binary_search(a, v) == -1


def test_tuple_input_and_negative_floats():
    data = (-10, -3, 0, 2.5, 8)
    assert binary_search(data, 2.5) == 3
    assert binary_search(data, 9) == -1
    assert binary_search(data, -11) == -1


def test_strings():
    words = ["apple", "banana", "cherry"]
    assert binary_search(words, "apple") == 0
    assert binary_search(words, "cherry") == 2
    assert binary_search(words, "date") == -1


def test_large_list_beyond_last():
    a = list(range(1000))
    assert binary_search(a, 999) == 999
    assert binary_search(a, 1000) == -1
    assert binary_search(a, 10**9) == -1


def test_never_reads_out_of_bounds():
    for n in range(0, 9):
        seq = StrictSeq(range(10, 10 + 10 * n, 10))
        for target in (5, 15, 10 * n + 5, 10 ** 6):
            assert binary_search(seq, target) == -1
        assert seq.bad_reads == []
