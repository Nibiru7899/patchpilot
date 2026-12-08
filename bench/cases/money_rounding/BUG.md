Bug: `money.to_money` converts to float and uses `round(x, 2)`. Floats like 2.675 are stored as 2.67499..., and round() uses banker's rounding, so half-cent amounts round down.
Fix: Quantize a Decimal with ROUND_HALF_UP: `Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)`.
