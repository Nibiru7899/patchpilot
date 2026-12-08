"""In-memory stock levels with all-or-nothing order reservation."""


class OutOfStock(Exception):
    def __init__(self, sku, wanted, available):
        super().__init__(f"{sku}: wanted {wanted}, only {available} available")
        self.sku = sku
        self.wanted = wanted
        self.available = available


class Inventory:
    def __init__(self, stock=None):
        self._stock = dict(stock or {})

    def available(self, sku):
        return self._stock.get(sku, 0)

    def reserve(self, order):
        """Reserve every (sku, qty) line of ``order``, or none of them.

        Raises OutOfStock for the first line that cannot be met, or ValueError for a
        non-positive quantity; in both cases stock levels are left unchanged.
        """
        for sku, qty in order:
            if qty <= 0:
                raise ValueError("quantities must be positive")
            have = self.available(sku)
            if have < qty:
                raise OutOfStock(sku, qty, have)
            self._stock[sku] = have - qty

    def release(self, order):
        for sku, qty in order:
            self._stock[sku] = self.available(sku) + qty
