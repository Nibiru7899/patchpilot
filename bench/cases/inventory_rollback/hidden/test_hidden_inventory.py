import pytest

from inventory import Inventory, OutOfStock


def test_duplicate_lines_exceeding_stock():
    inv = Inventory({"nut": 5})
    with pytest.raises(OutOfStock):
        inv.reserve([("nut", 3), ("nut", 3)])
    assert inv.available("nut") == 5


def test_invalid_quantity_midway_leaves_stock_unchanged():
    inv = Inventory({"a": 4, "b": 4})
    with pytest.raises(ValueError):
        inv.reserve([("a", 1), ("b", 0)])
    assert inv.available("a") == 4


def test_error_details_and_unknown_sku():
    inv = Inventory({"a": 4})
    with pytest.raises(OutOfStock) as info:
        inv.reserve([("a", 1), ("ghost", 1)])
    assert info.value.sku == "ghost"
    assert info.value.available == 0
    assert inv.available("a") == 4


def test_reserve_then_release_round_trip():
    inv = Inventory({"a": 4, "b": 1})
    order = [("a", 2), ("b", 1)]
    inv.reserve(order)
    inv.release(order)
    assert (inv.available("a"), inv.available("b")) == (4, 1)
    inv.reserve(order)
    assert (inv.available("a"), inv.available("b")) == (2, 0)
