"""Compare semantic version strings (MAJOR.MINOR.PATCH[-PRERELEASE])."""


def parse(version):
    core, _, pre = version.partition("-")
    parts = core.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"not a semantic version: {version!r}")
    return parts, pre


def compare(a, b):
    """Return -1, 0 or 1 as version ``a`` is older than, equal to or newer than ``b``.

    A pre-release (1.0.0-rc1) is older than the same version without one.
    """
    core_a, pre_a = parse(a)
    core_b, pre_b = parse(b)
    if core_a != core_b:
        return -1 if core_a < core_b else 1
    if pre_a == pre_b:
        return 0
    if not pre_a:
        return 1
    if not pre_b:
        return -1
    return -1 if pre_a < pre_b else 1


def latest(versions):
    """Return the newest version string from a non-empty iterable."""
    best = None
    for v in versions:
        if best is None or compare(v, best) > 0:
            best = v
    return best
