"""Latency report for a batch of request timings (milliseconds)."""

from stats import percentile


def latency_summary(timings_ms):
    return {
        "count": len(timings_ms),
        "p50": round(percentile(timings_ms, 50), 3),
        "p95": round(percentile(timings_ms, 95), 3),
        "max": max(timings_ms),
    }


def slo_breached(timings_ms, p95_limit_ms):
    """True if the 95th-percentile latency is above the limit."""
    return percentile(timings_ms, 95) > p95_limit_ms
