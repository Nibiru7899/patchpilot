Bug: `deep_merge` copies only the top level (`dict(base)`), then `_merge_into` writes into the nested dicts it shares with `base`, mutating the caller's defaults.
Fix: Build nested results recursively: `result[key] = deep_merge(result[key], value)`.
