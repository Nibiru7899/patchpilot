from datetime import datetime, timedelta, timezone

from events import dedupe, parse_ts


def test_negative_half_hour_offset():
    assert parse_ts("2024-03-01T04:30:00-05:30") == datetime(2024, 3, 1, 10, tzinfo=timezone.utc)


def test_conversion_crosses_midnight():
    assert parse_ts("2024-01-01T01:00:00+03:00") == datetime(2023, 12, 31, 22, tzinfo=timezone.utc)


def test_result_is_utc():
    assert parse_ts("2024-06-01T00:00:00+09:00").utcoffset() == timedelta(0)


def test_different_ids_kept_and_order_preserved():
    events = [
        {"id": "a", "ts": "2024-03-01T10:00:00"},
        {"id": "b", "ts": "2024-03-01T05:00:00-05:00"},
        {"id": "a", "ts": "2024-03-01T11:00:00+01:00"},
        {"id": "a", "ts": "2024-03-01T11:00:00"},
    ]
    assert dedupe(events) == [events[0], events[1], events[3]]
