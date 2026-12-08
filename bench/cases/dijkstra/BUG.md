Bug: `shortest_path` adds a neighbour to `visited` as soon as it is discovered and never relaxes it again, so it returns the first path found rather than the cheapest one.
Fix: Mark a node done when it is popped (skip stale heap entries), and relax an edge whenever it gives a strictly smaller distance.
