# 20261216-mdpi-rev-sweep-configs: P007 threshold sweep in three further configurations
Status: done. Requested by the co-author review of 2026-12-16 (comment R1.C22 / reviewer R1.7: other workloads and thresholds).

## Setup
- DriveBy v3.3.0 binary `driveby-cli/driveby-v2` (de9a2bb), `load-only`, reference spec `apis/perfect-api/openapi.json`, `--auth-api-key k`, min success rate 0.99.
- Service: reference implementation with injected `asyncio.sleep(DELAY_MS)` (`tools/revision/runtime/variants/delay`), one container (`svc.sh`), restarted per run.
- Delays relative to threshold T: 0, T-100, T-3, T-2, T, T+100 ms; 5 repetitions per cell; 90 runs, sequential, idle host, whole script under a 4 GB memory scope.
  - A: 50 users, 15 s, T = 200 ms (750 requests per run)
  - B: 10 users, 15 s, T = 500 ms (150 requests)
  - C: 10 users, 60 s, T = 200 ms (600 requests)
- Script `tools/revision/runtime-v3/exp5_sweep_configs.py`; raw `p007_sweep_configs.jsonl`; log `../sweep-configs.log`.

## Results (P95 median and range over 5 runs; pass count)
| conf | T-100 | T-3 | T-2 | T | T+100 |
|---|---|---|---|---|---|
| A 50 u, 15 s, 200 ms | 103.0 (102.9-103.6) 5/5 | 199.7 (199.4-199.7) 5/5 | 200.6 (200.5-200.7) 0/5 | 202.9 0/5 | 303.1 0/5 |
| B 10 u, 15 s, 500 ms | 402.7 (402.6-402.9) 5/5 | 499.5 (499.5-499.6) 5/5 | 500.5 (500.4-500.6) 0/5 | 502.7 0/5 | 602.8 0/5 |
| C 10 u, 60 s, 200 ms | 102.9 5/5 | 199.7 (199.6-199.8) 5/5 | 200.6 (200.5-200.8) 0/5 | 202.8 0/5 | 302.9 0/5 |
Delay 0: P95 1.8-2.7 ms, pass 5/5 in all three. Success rate 100% in all 90 runs. No cell has mixed verdicts.

## Reading
In every configuration the verdict switches between T-3 and T-2 ms of injected delay, the measured P95 exceeds the delay by 2.5-3 ms, and the spread within a cell is at most 0.7 ms. Higher load (50 users), another threshold (500 ms) and a 4x longer window did not produce flapping on this idle host. This repeats the result of the original sweep (10 users, 15 s, 200 ms); it does not exercise co-tenanted conditions.
