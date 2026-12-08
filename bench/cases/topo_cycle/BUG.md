Bug: Kahn's algorithm stops when no step has in-degree 0; the steps left over are on or behind a cycle, but the function returns the partial order instead of raising.
Fix: After the loop, raise CycleError if `len(order) != len(nodes)`.
