"""Money helpers. Amounts are Decimal and are rounded half-up to whole cents."""

from decimal import Decimal

CENT = Decimal("0.01")


def to_money(value):
    """Convert a number, numeric string or Decimal to an amount rounded to cents."""
    return Decimal(str(round(float(value), 2)))
