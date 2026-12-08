Bug: `parse` returns the MAJOR.MINOR.PATCH parts as a list of strings, and `compare` orders them lexicographically ("10" < "9").
Fix: Convert the parts to integers: `return tuple(int(p) for p in parts), pre`.
