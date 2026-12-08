import pytest

from inventory import Inventory, OutOfStock


def test_reserve_reduces_stock():
    inv = Inventory({"apple": 5, "pear": 2})
    inv.reserve([("apple", 3), ("pear", 2)])
    assert inv.available("apple") == 2
    assert inv.available("pear") == 0


def test_out_of_stock_raises():
    inv = Inventory({"apple": 1})
    with pytest.raises(OutOfStock):
        inv.reserve([("apple", 2)])


def test_failed_order_leaves_stock_unchanged():
    inv = Inventory({"apple": 5, "pear": 1})
    with pytest.raises(OutOfStock):
        inv.reserve([("apple", 3), ("pear", 4)])
    assert inv.available("apple") == 5
    assert inv.available("pear") == 1
