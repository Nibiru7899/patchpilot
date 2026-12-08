"""Shopping cart with per-line percentage discounts and sales tax."""

from decimal import Decimal

from money import to_money


class Cart:
    def __init__(self, tax_rate="0"):
        self.tax_rate = Decimal(str(tax_rate))
        self.lines = []

    def add(self, name, unit_price, qty=1, discount_pct=0):
        if qty <= 0:
            raise ValueError("qty must be positive")
        self.lines.append((name, Decimal(str(unit_price)), qty, Decimal(str(discount_pct))))

    def line_total(self, index):
        _, price, qty, pct = self.lines[index]
        return to_money(price * qty * (1 - pct / 100))

    def subtotal(self):
        return sum((self.line_total(i) for i in range(len(self.lines))), Decimal("0"))

    def tax(self):
        return to_money(self.subtotal() * self.tax_rate)

    def total(self):
        return self.subtotal() + self.tax()
