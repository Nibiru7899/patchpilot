Bug: In `window_max`, indices are expired with `dq[0] < i - k`. The window for position i is `i-k+1 .. i`, so index `i - k` is already outside and must be removed too.
Fix: Change the expiry condition to `dq[0] <= i - k`.
