from report import latency_summary, slo_breached


def test_single_value():
    assert latency_summary([12]) == {"count": 1, "p50": 12, "p95": 12, "max": 12}


def test_summary_four_values():
    out = latency_summary([40, 10, 30, 20])
    assert out["p50"] == 25.0
    assert out["p95"] == 38.5
    assert out["max"] == 40


def test_slo_not_breached_just_under():
    assert slo_breached([10, 20, 30, 40], 38.6) is False
