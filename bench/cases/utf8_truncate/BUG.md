Bug: The function compares `len(text)` (characters) with a byte limit and slices by characters, so multi-byte characters make the output exceed `max_bytes`.
Fix: Encode to UTF-8, compare and slice the bytes (leaving room for the encoded ellipsis), and decode with errors='ignore' so a partial character at the cut is dropped.
