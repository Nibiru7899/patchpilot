Bug: `parse_ts` uses `dt.replace(tzinfo=timezone.utc)` for every timestamp. For an aware timestamp such as `+02:00` this relabels the wall time as UTC instead of converting it.
Fix: Only `replace` naive datetimes; convert aware ones with `dt.astimezone(timezone.utc)`.
