from datetime import datetime, timezone

from events import dedupe, parse_ts


def test_naive_is_utc():
    assert parse_ts("2024-03-01T10:00:00") == datetime(2024, 3, 1, 10, tzinfo=timezone.utc)


def test_offset_is_converted():
    dt = parse_ts("2024-03-01T10:00:00+02:00")
    assert dt.hour == 8


def test_same_instant_different_offsets_deduped():
    events = [
        {"id": "e1", "ts": "2024-03-01T10:00:00+00:00"},
        {"id": "e1", "ts": "2024-03-01T12:00:00+02:00"},
    ]
    assert dedupe(events) == events[:1]
