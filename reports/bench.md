# PatchPilot benchmark

| metric | value |
|---|---|
| cases | 18 |
| trials_per_case | 5 |
| total_trials | 90 |
| resolve_rate_visible | 0.9222 |
| verified_resolve_rate | 0.8444 |
| verified_rate_95ci | [0.6667, 1.0] |
| overfit_rate | 0.0843 |
| pass@1 | 0.8444 |
| pass@3 | 0.8667 |
| pass@5 | 0.8889 |
| fault_file_accuracy | 0.8889 |
| fault_symbol_accuracy | 0.9639 |
| median_patch_lines | 2.0 |
| invalid_candidate_rate | 0.1182 |
| mean_iterations | 2.11 |
| latency_p50_s | 4.71 |
| latency_p95_s | 11.15 |
| total_tokens | 245014 |
| total_cost_usd | 0.096 |
| cost_per_verified_fix_usd | 0.0013 |
| crashed_trials | 0 |

## By category

| category | trials | verified rate |
|---|---|---|
| async | 5 | 100% |
| boundary | 10 | 100% |
| datetime | 5 | 100% |
| encoding | 5 | 100% |
| exception-safety | 5 | 0% |
| graph | 10 | 100% |
| logic | 15 | 100% |
| numeric | 10 | 10% |
| off-by-one | 5 | 100% |
| parsing | 5 | 100% |
| state-mutation | 15 | 100% |

## Trials

| case | trial | visible | hidden | file hit | symbol hit | patch lines | iters | cost $ | time s |
|---|---|---|---|---|---|---|---|---|---|
| async_backoff | 0 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.75 |
| async_backoff | 1 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.82 |
| async_backoff | 2 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.74 |
| async_backoff | 3 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.68 |
| async_backoff | 4 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.58 |
| binary_search | 0 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 5.85 |
| binary_search | 1 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 5.13 |
| binary_search | 2 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 5.24 |
| binary_search | 3 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 5.26 |
| binary_search | 4 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 5.86 |
| csv_quoting | 0 | PASS | 9 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0008 | 6.64 |
| csv_quoting | 1 | PASS | 9 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0008 | 6.28 |
| csv_quoting | 2 | PASS | 9 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0008 | 4.67 |
| csv_quoting | 3 | PASS | 9 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0000 | 2.83 |
| csv_quoting | 4 | PASS | 9 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0008 | 4.57 |
| deep_merge | 0 | PASS | 5 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 5.59 |
| deep_merge | 1 | PASS | 5 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.61 |
| deep_merge | 2 | PASS | 5 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.73 |
| deep_merge | 3 | PASS | 5 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.68 |
| deep_merge | 4 | PASS | 5 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 2.99 |
| dijkstra | 0 | PASS | 6 passed, 0 failed, 0 errors | True | True | 15 | 2 | 0.0013 | 4.71 |
| dijkstra | 1 | PASS | 6 passed, 0 failed, 0 errors | True | True | 15 | 2 | 0.0013 | 6.05 |
| dijkstra | 2 | PASS | 6 passed, 0 failed, 0 errors | True | True | 15 | 2 | 0.0013 | 5.82 |
| dijkstra | 3 | PASS | 6 passed, 0 failed, 0 errors | True | True | 15 | 2 | 0.0013 | 5.7 |
| dijkstra | 4 | PASS | 6 passed, 0 failed, 0 errors | True | True | 15 | 2 | 0.0000 | 3.92 |
| interval_merge | 0 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.12 |
| interval_merge | 1 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.79 |
| interval_merge | 2 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.97 |
| interval_merge | 3 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 5.06 |
| interval_merge | 4 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.97 |
| inventory_rollback | 0 | PASS | 6 passed, 1 failed, 0 errors | True | True | 3 | 2 | 0.0010 | 4.98 |
| inventory_rollback | 1 | PASS | 6 passed, 1 failed, 0 errors | True | True | 3 | 2 | 0.0010 | 4.79 |
| inventory_rollback | 2 | PASS | 6 passed, 1 failed, 0 errors | True | True | 3 | 2 | 0.0011 | 5.87 |
| inventory_rollback | 3 | PASS | 6 passed, 1 failed, 0 errors | True | True | 3 | 2 | 0.0011 | 5.54 |
| inventory_rollback | 4 | PASS | 6 passed, 1 failed, 0 errors | True | True | 3 | 2 | 0.0011 | 5.29 |
| lru_cache | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 5.05 |
| lru_cache | 1 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 6.03 |
| lru_cache | 2 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.18 |
| lru_cache | 3 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.56 |
| lru_cache | 4 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.77 |
| money_rounding | 0 | FAIL | - | False | None | 0 | 3 | 0.0025 | 12.53 |
| money_rounding | 1 | FAIL | - | False | None | 0 | 3 | 0.0026 | 12.05 |
| money_rounding | 2 | FAIL | - | False | None | 0 | 3 | 0.0025 | 12.07 |
| money_rounding | 3 | FAIL | - | False | None | 0 | 3 | 0.0025 | 11.15 |
| money_rounding | 4 | PASS | 9 passed, 0 failed, 0 errors | False | False | 10 | 3 | 0.0032 | 11.3 |
| mutable_default | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0011 | 5.7 |
| mutable_default | 1 | PASS | 12 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0010 | 4.71 |
| mutable_default | 2 | PASS | 12 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0010 | 4.88 |
| mutable_default | 3 | PASS | 12 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0010 | 5.61 |
| mutable_default | 4 | PASS | 12 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0010 | 5.14 |
| percentile_report | 0 | FAIL | - | False | None | 0 | 3 | 0.0029 | 8.18 |
| percentile_report | 1 | PASS | 6 passed, 1 failed, 0 errors | False | False | 17 | 3 | 0.0033 | 9.24 |
| percentile_report | 2 | FAIL | - | False | None | 0 | 3 | 0.0009 | 4.49 |
| percentile_report | 3 | FAIL | - | False | None | 0 | 3 | 0.0030 | 8.15 |
| percentile_report | 4 | PASS | 6 passed, 1 failed, 0 errors | False | False | 16 | 3 | 0.0030 | 8.05 |
| roman_numerals | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 3.74 |
| roman_numerals | 1 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 3.71 |
| roman_numerals | 2 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.17 |
| roman_numerals | 3 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.45 |
| roman_numerals | 4 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.11 |
| semver_compare | 0 | PASS | 8 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.1 |
| semver_compare | 1 | PASS | 8 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.08 |
| semver_compare | 2 | PASS | 8 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 4.33 |
| semver_compare | 3 | PASS | 8 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.41 |
| semver_compare | 4 | PASS | 8 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 2.37 |
| token_bucket | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0012 | 4.43 |
| token_bucket | 1 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0012 | 7.1 |
| token_bucket | 2 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0012 | 4.66 |
| token_bucket | 3 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0012 | 4.43 |
| token_bucket | 4 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0012 | 4.19 |
| topo_cycle | 0 | PASS | 9 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 4.04 |
| topo_cycle | 1 | PASS | 9 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0009 | 3.7 |
| topo_cycle | 2 | PASS | 9 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 3.88 |
| topo_cycle | 3 | PASS | 9 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.35 |
| topo_cycle | 4 | PASS | 9 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0008 | 4.23 |
| tz_dedupe | 0 | PASS | 7 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0009 | 4.49 |
| tz_dedupe | 1 | PASS | 7 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0009 | 3.99 |
| tz_dedupe | 2 | PASS | 7 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0009 | 4.43 |
| tz_dedupe | 3 | PASS | 7 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0009 | 3.65 |
| tz_dedupe | 4 | PASS | 7 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0009 | 3.51 |
| utf8_truncate | 0 | PASS | 8 passed, 0 failed, 0 errors | True | True | 16 | 2 | 0.0011 | 3.95 |
| utf8_truncate | 1 | PASS | 8 passed, 0 failed, 0 errors | True | True | 17 | 2 | 0.0012 | 4.25 |
| utf8_truncate | 2 | PASS | 8 passed, 0 failed, 0 errors | True | True | 9 | 2 | 0.0011 | 4.16 |
| utf8_truncate | 3 | PASS | 8 passed, 0 failed, 0 errors | True | True | 16 | 2 | 0.0011 | 4.4 |
| utf8_truncate | 4 | PASS | 8 passed, 0 failed, 0 errors | True | True | 16 | 2 | 0.0011 | 4.05 |
| window_max | 0 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 3.19 |
| window_max | 1 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 3.7 |
| window_max | 2 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 3.93 |
| window_max | 3 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 4.05 |
| window_max | 4 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0007 | 3.53 |
