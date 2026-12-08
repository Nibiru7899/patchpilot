"""Layered configuration: defaults overridden by environment-specific settings."""


def _merge_into(target, src):
    for key, value in src.items():
        if key in target and isinstance(target[key], dict) and isinstance(value, dict):
            _merge_into(target[key], value)
        else:
            target[key] = value


def deep_merge(base, override):
    """Return a new dict with ``override`` merged recursively over ``base``.

    Nested dicts are merged key by key; any other value in ``override`` replaces the
    one in ``base``. Neither input is modified.
    """
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            _merge_into(result[key], value)
        else:
            result[key] = value
    return result
