from decimal import Decimal

from cart import Cart


def test_one_point_zero_zero_five():
    cart = Cart()
    cart.add("x", "1.005")
    assert cart.line_total(0) == Decimal("1.01")


def test_discount_producing_half_cent():
    cart = Cart()
    cart.add("y", "0.25", discount_pct=50)  # 0.125
    assert cart.line_total(0) == Decimal("0.13")


def test_many_lines_and_tax():
    cart = Cart(tax_rate="0.075")
    for _ in range(3):
        cart.add("z", "0.335")  # 0.34 each
    assert cart.subtotal() == Decimal("1.02")
    assert cart.tax() == Decimal("0.08")  # 0.0765
    assert cart.total() == Decimal("1.10")


def test_rounds_to_two_places_only():
    cart = Cart()
    cart.add("pi", "3.14159")
    assert cart.line_total(0) == Decimal("3.14")


def test_large_amount_half_up():
    cart = Cart()
    cart.add("car", "19999.995")
    assert cart.line_total(0) == Decimal("20000.00")
