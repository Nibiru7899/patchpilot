Bug: `Inventory.reserve` writes each line's new level into `self._stock` before checking the remaining lines, so an OutOfStock (or ValueError) part-way through leaves a partial reservation.
Fix: Apply the order to a copy of the stock and only assign it back after every line has been checked (this also handles the same SKU appearing on several lines).
