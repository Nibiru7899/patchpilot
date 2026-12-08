# PatchPilot benchmark

| metric | value |
|---|---|
| cases | 18 |
| trials_per_case | 1 |
| total_trials | 18 |
| resolve_rate_visible | 1.0 |
| verified_resolve_rate | 1.0 |
| verified_rate_95ci | [1.0, 1.0] |
| overfit_rate | 0.0 |
| pass@1 | 1.0 |
| fault_file_accuracy | 1.0 |
| fault_symbol_accuracy | 1.0 |
| median_patch_lines | 2.0 |
| invalid_candidate_rate | 0.0 |
| mean_iterations | 2.0 |
| latency_p50_s | 4.88 |
| latency_p95_s | 5.55 |
| total_tokens | 32832 |
| total_cost_usd | 0.0 |
| cost_per_verified_fix_usd | 0.0 |
| crashed_trials | 0 |

## By category

| category | trials | verified rate |
|---|---|---|
| async | 1 | 100% |
| boundary | 2 | 100% |
| datetime | 1 | 100% |
| encoding | 1 | 100% |
| exception-safety | 1 | 100% |
| graph | 2 | 100% |
| logic | 3 | 100% |
| numeric | 2 | 100% |
| off-by-one | 1 | 100% |
| parsing | 1 | 100% |
| state-mutation | 3 | 100% |

## Trials

| case | trial | visible | hidden | file hit | symbol hit | patch lines | iters | cost $ | time s |
|---|---|---|---|---|---|---|---|---|---|
| async_backoff | 0 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 4.88 |
| binary_search | 0 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 4.89 |
| csv_quoting | 0 | PASS | 9 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0000 | 4.78 |
| deep_merge | 0 | PASS | 5 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 4.81 |
| dijkstra | 0 | PASS | 6 passed, 0 failed, 0 errors | True | True | 15 | 2 | 0.0000 | 4.78 |
| interval_merge | 0 | PASS | 13 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 4.87 |
| inventory_rollback | 0 | PASS | 7 passed, 0 failed, 0 errors | True | True | 6 | 2 | 0.0000 | 4.77 |
| lru_cache | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 4.87 |
| money_rounding | 0 | PASS | 9 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0000 | 5.5 |
| mutable_default | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 3 | 2 | 0.0000 | 5.5 |
| percentile_report | 0 | PASS | 7 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 5.51 |
| roman_numerals | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 5.5 |
| semver_compare | 0 | PASS | 8 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 5.52 |
| token_bucket | 0 | PASS | 12 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 5.56 |
| topo_cycle | 0 | PASS | 9 passed, 0 failed, 0 errors | True | True | 3 | 2 | 0.0000 | 5.55 |
| tz_dedupe | 0 | PASS | 7 passed, 0 failed, 0 errors | True | True | 4 | 2 | 0.0000 | 5.44 |
| utf8_truncate | 0 | PASS | 8 passed, 0 failed, 0 errors | True | True | 10 | 2 | 0.0000 | 2.17 |
| window_max | 0 | PASS | 6 passed, 0 failed, 0 errors | True | True | 2 | 2 | 0.0000 | 2.17 |
