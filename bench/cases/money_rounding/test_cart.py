from decimal import Decimal

from cart import Cart


def test_simple_total():
    cart = Cart()
    cart.add("book", "12.00", qty=2)
    assert cart.total() == Decimal("24.00")


def test_discount_applied():
    cart = Cart()
    cart.add("lamp", "40.00", discount_pct=25)
    assert cart.line_total(0) == Decimal("30.00")


def test_half_cent_line_rounds_up():
    cart = Cart()
    cart.add("gum", "2.675")
    assert cart.line_total(0) == Decimal("2.68")


def test_half_cent_tax_rounds_up():
    cart = Cart(tax_rate="0.1")
    cart.add("pen", "1.25")
    assert cart.tax() == Decimal("0.13")
    assert cart.total() == Decimal("1.38")
