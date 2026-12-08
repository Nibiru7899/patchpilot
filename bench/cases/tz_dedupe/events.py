"""Normalise event timestamps and drop duplicate deliveries."""

from datetime import datetime, timezone


def parse_ts(value):
    """Parse an ISO-8601 timestamp into an aware UTC datetime.

    Naive timestamps (no offset) are assumed to already be in UTC.
    """
    dt = datetime.fromisoformat(value)
    return dt.replace(tzinfo=timezone.utc)


def dedupe(events):
    """Keep the first event for each (id, instant) pair, preserving input order.

    Re-deliveries of one event may write the same instant with different UTC offsets.
    """
    seen = set()
    out = []
    for ev in events:
        key = (ev["id"], parse_ts(ev["ts"]))
        if key not in seen:
            seen.add(key)
            out.append(ev)
    return out
