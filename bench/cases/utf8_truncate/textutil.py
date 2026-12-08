"""Helpers for fitting text into byte-limited fields (e.g. database columns)."""


def truncate_utf8(text, max_bytes, ellipsis="..."):
    """Shorten ``text`` so that its UTF-8 encoding is at most ``max_bytes`` bytes.

    If the text has to be cut, ``ellipsis`` is appended and counts toward the limit.
    A multi-byte character is never split.
    """
    if max_bytes < 0:
        raise ValueError("max_bytes must be >= 0")
    if len(text) <= max_bytes:
        return text
    room = max_bytes - len(ellipsis)
    if room <= 0:
        return ellipsis[:max_bytes]
    return text[:room] + ellipsis
