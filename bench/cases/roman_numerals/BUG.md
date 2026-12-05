Bug: the look-ahead guard is `i < len(s) - 2`, so the second-to-last digit is never compared with the last one; a trailing subtractive pair (IV, IX, XL, ...MCMXCIV) is added instead of subtracted.
Fix: use `i < len(s) - 1` (equivalently `i + 1 < len(s)`) in `roman.py`.
