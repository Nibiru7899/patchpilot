Bug: `stats.percentile` computes the rank as `len(data) * q / 100`. Linear interpolation between closest ranks (numpy's default) uses `(len(data) - 1) * q / 100`. The clamping lines hide the error at q=100.
Fix: `pos = (len(data) - 1) * q / 100` in stats.py.
