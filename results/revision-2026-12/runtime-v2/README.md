# 20261210-mdpi-rev-runtime-v2: re-run of the P006/P007 runtime experiments with the fixed DriveBy (v2)
Brief: tracking/briefs/20261210-mdpi-rev-runtime-v2.md        Status: partial (see Caveats)

## Question(s)
R1.7, R1.3, R1.2/R2.4, R2.6 (G4), R2.7 after the code fixes: does v2 detect the 7 injected conformance faults, what does it report on the unmodified reference, is it still repeatable, and what happens to the resource-dependency and bad-docs cases.

## Setup
- Same scripts, variants, ports, seeds and settings as the first run (`tools/revision/runtime/`, README `results/revision-2026-12/runtime/README.md`); only the binary was swapped. New copies (originals untouched): `tools/revision/runtime-v2/{lib,exp1,exp2,exp_g4,exp3,exp4,analyze1,analyze3}_v2.py`. `lib_v2.py` points at `driveby-cli/driveby-v2` and writes to this directory; variants, `svc.sh`, spec and image come from `tools/revision/runtime/`.
- Binary: `driveby-cli/driveby-v2`. Brief: branch fix/revision-determinism-conformance, commit 592b411. The coordinator reports the binary was rebuilt at about 20:44-20:50 from commit 10ad970 ("sort summary categories/tags and remaining scheme/operationId loops"); P006/P007 code unchanged. The binary file changed size (18,099,292 -> 18,096,539 bytes) while this run was in progress, and I did not record the sha per step. So I cannot say which build each step used; most likely Task 1 and P006 x30 (started about 20:41-20:43) used 592b411 and part or all of P007/sweep used 10ad970. Final sha256 prefix 0677e44994bf6b96. Since only static-report ordering changed, no effect on the numbers below is expected, but this is not verified.
- Old binary (d8bfa65) numbers are quoted from the first README (not re-run). Schemathesis was not re-run (reused from the first README).
- Services: container image `driveby-rt-base`, containers `rt-*`, one uvicorn worker, fresh container per measured run. Workstation: >= 21 GB available throughout.

## Commands
```
cd ~/development/driveby/tools/revision/runtime-v2
python3 exp1_v2.py           # task 1 (DriveBy only, auth and noauth)
python3 exp3_v2.py p006      # 30 fresh runs each: reference, broken-api
python3 exp3_v2.py p007      # 30 fresh runs each: reference, slow-api (10 users x 15 s, 200 ms, 99%)
EXTRA_DELAYS="197 198" python3 exp4_v2.py   # reduced sweep, 5 repeats
python3 exp2_v2.py; python3 exp_g4_v2.py    # task 2, G4
python3 analyze3_v2.py
```
Logs: `*_v2.log` here. Raw: `task1/`, `task2/`, `task3/`, `g4/`.

## Results

### Task 1: P006 on reference + 7 faults (old = first run, new = v2)
Verdict is "fail" when any operation has status failed/warning.

| variant | old verdict (auth) | v2 verdict (auth) | v2 new findings relative to v2 reference (auth) | v2 verdict, no credentials | v2 new findings, no credentials |
|---|---|---|---|---|---|
| reference | pass | **FAIL (6/8 ops)** | (baseline: 11 distinct findings, see below) | pass (7 skipped 401) | baseline |
| a_wrong_type | pass | FAIL | `price: expected number, got string` on GET /products, POST /products | pass | none |
| a2 (by-id op) | pass | FAIL | none (op only returns 404) | pass | none |
| b_missing_field | pass | FAIL | `missing required property "id"` / `"created_at"` on GET /products (array items) and POST /products | pass | none |
| c_auth_bypass | pass | FAIL | none new; the bypass is NOT reported for GET /products | FAIL (1/8) | GET /products now 200 and fails with the same date-time findings as the baseline; the failure text does not mention authentication |
| d_auth_500 | pass | FAIL | POST /tasks, POST /test/echo: "Protected operation answers an unauthenticated request with a server error (HTTP 500)" | FAIL (7/8) | all 7 ops 500 with undocumented-body findings |
| e_content_type | pass | FAIL | `Content-Type text/plain is not declared for status 200/201` on GET /products, POST /products | pass | none |
| f_value_drift (known negative) | pass | FAIL (baseline only) | none | pass | none |

Because the reference itself fails, the verdict no longer separates fault from reference. Detection must be read from the per-finding differences (column 4): v2 adds a specific finding for a, b, e and d(auth probe, 2 of 8 protected ops; the other protected ops already failed on the baseline findings). Not detected: a2 (never reaches 200), c (no auth-bypass finding was produced for GET /products with credentials configured; I did not investigate why, e.g. whether the probe is skipped when the operation already has findings), f (expected). In the no-credential run c and d change the verdict to FAIL (c only because GET /products now returns 200 and hits the baseline date-time findings, d because every operation returns 500).
Old DriveBy: 0/7 verdicts fail. v2: verdict "fail" on 7/7 variants and on the reference, so verdict-level detection is 0 information; finding-level detection 4 of 7 (a, b, d, e) plus one trace-free (c, a2, f). Schemathesis (old run, reused): detected a, a2, b, c, d, e; not f.

#### v2 findings on the unmodified reference (auth), exactly (11 distinct after masking values; 6 of 8 ops fail)
1. GET /products 200: `created_at` and `updated_at` "not an RFC 3339 date-time" (naive timestamp without timezone, e.g. `2026-12-10T18:41:39.588683`) on each array item.
2. POST /products 201: same for `created_at`, `updated_at`.
3. DELETE, GET, PUT /products/{product_id} 404: `missing required property "error"` and `"code"` (the 404 body is FastAPI's `{"detail": ...}`, not the spec's ErrorResponse). 6 findings.
4. GET /test/health 200: "Protected operation accepts an unauthenticated request (HTTP 200)" (spec has no operation-level override, so it inherits the global security requirement, while the implementation serves health publicly).
Passing: POST /tasks (201), POST /test/echo (200). Items 1-3 correspond to Schemathesis ST108 findings on the same reference (naive date-time, 404 wrapper); item 4 relates to the ST401 family. Items 1-3 are genuine spec/implementation divergences; whether item 4 is a defect or a spec omission is a judgement (PROVISIONAL: genuine divergence, not a harness error). Relative to the paper's "reference passes everything" positive control, v2 reports 11 distinct findings on the reference (6 failing operations), where old DriveBy reported 0 failures. Schemathesis reported 19.
No-credential reference run: pass, 7 ops skipped (401), GET /test/health success.
Time: DriveBy wall per run in `task1/summary.json` (tens of ms).

### Task 3: repeatability (30 fresh runs each)
| | old (first run) | v2 |
|---|---|---|
| P006 reference | pass 30/30 | **fail 30/30**, 1 distinct per-op pattern in 30/30 runs (flip rate 0) |
| P006 broken-api | fail 30/30 | fail 30/30, 1 distinct pattern; findings: GET /products 418 warning, POST /products 200 warning, GET /products/{id} 200 missing-required (now `failed`, was a warning on a success op), 404 body findings on 3 ops, GET /test/health auth finding |
| P007 reference (10 users x 15 s, 200 ms, 99%) | pass 30/30, P95 median 1.74 ms, success 99.33% | **fail 30/30**, P95 median 1.86 ms (IQR 1.78-1.91, max 3.34), success 71.33% in all 30 (107/150) |
| P007 slow-api | fail 30/30, P95 median 501.52 ms, P50 1.37 ms | fail 30/30, P95 median 502.48 ms (IQR 502.43-502.58), **P50 501.32 ms**, success 71.33% in all 30 |
P007 now fails the reference solely on the success-rate criterion (message: "Success rate (71.33%) below target (99.00%)"); latency is unchanged. 43 of 150 requests are counted as unsuccessful, identically in all 60 runs: consistent with about 2 of 7 round-robin targets being non-documented/5xx statuses under P007's request derivation, but I did not capture per-target statuses, so which operations fail is not established. On slow-api P50 is now about 501 ms (old: 1.4 ms), i.e. v2's target set/order puts the slow handlers on most requests; flip rate 0 for all verdicts.

Reduced sweep (10 users, 15 s, 200 ms, 5 repeats per cell, delay variant): P95 median 1.8 / 102.7 / 199.6 (197 ms) / 200.6 (198 ms) / 202.6 (200 ms) / 302.8 (300 ms) ms. P95-only pass at 200 ms: 5/5, 5/5, 5/5, 0/5, 0/5, 0/5; 0 of 6 cells flap. With the success criterion every cell fails (success 71.33% everywhere), so the real v2 verdict is fail in 30/30 sweep runs. Boundary unchanged from old (197 pass, 198 fail). Full table: `task3/table_task3.md`.

### Task 2: resource dependencies (v2; old verdict in brackets)
| store / spec | v2 verdict | {id} ops |
|---|---|---|
| reference, ref spec | FAIL [pass] | 404 x3, each `failed` (404 body lacks `error`,`code`) [success] |
| empty store, ref spec | FAIL [pass] | same |
| empty store, spec without 404 | FAIL [FAIL] | 3 x `warning` (undocumented 404) |
| reference, spec without 404 | FAIL [FAIL] | same |
| example id seeded, ref spec (10) | FAIL 10/10 [pass 10/10] | DELETE 204 success always; GET and PUT 404 `failed` in 10/10 |
| seeded, spec without 404 (10) | FAIL 10/10 [fail 9/10] | DELETE 204; GET/PUT 404 warning in 10/10 |
| seeded + id dropped (10) | FAIL 10/10 [pass 10/10] | GET/PUT 404 in 10/10 |
Note: in 10/10 seeded runs GET and PUT saw 404 (old: GET 404 10/10, PUT 200 in 2/10); v2's sorted iteration visits DELETE first (deterministic order), removing the fixture before GET/PUT. The order-dependence of Task 2 is therefore replaced by a fixed order that always puts DELETE first; the 2xx paths of GET/PUT are never exercised. No data flow between operations still exists. All verdicts are FAIL for reference-related reasons, so this task cannot isolate the dependency effect except by comparing per-op statuses.

### G4: bad-docs spec (served by the bad-docs service)
- bad-docs impl + served spec, auth: FAIL [old pass]. GET /products fails (date-time, same as reference); GET /test/health fails (unauthenticated access); POST /products, PUT/GET/DELETE /products/{id} are `success` with 422 and now carry the note "only a documented error response (HTTP 422) was exercised; the success path was not tested"; POST /tasks 201 and POST /test/echo 200 success.
- reference impl + same spec: identical (FAIL, same two findings, same four 422 notes).
- No credentials, both: pass, 7 skipped. So v2 makes the placeholder-driven 422 pass visible as a note, but the verdict on both implementations is decided by the same two findings, i.e. it does not distinguish the bad-docs service from the reference. G4 counterfactual (static gate before runtime) still shows: a poor spec yields weaker runtime evidence, which v2 now labels, rather than a failure.

## Caveats
- Binary identity per step is uncertain (two builds, see Setup); the sha was not recorded per step.
- Task 1 compares v2 to old by finding, but the v2 reference baseline already fails, so verdict-level "detection" is meaningless; the table reports per-finding differences (one run per variant; the P006 verdict is deterministic, 30/30 patterns identical on reference and broken-api).
- c_auth_bypass: absence of a bypass finding is an observation, not an explanation.
- P007 71.33% success: cause not identified (no per-target capture). Slow-api P50 change likewise.
- Sweep reduced as in the first run (one grid, 5 repeats); G4 uses the served bad-docs spec (repo file is `{}`); Schemathesis not re-run; variants hand-designed; single machine, idle.
- The first-run README numbers for old DriveBy are quoted, not re-measured here.
- Time budget: Task 2 and G4 run once each (n as above), no extra variants (e.g. 422 undocumented).

## Provisional items
- PROVISIONAL: the 4 v2 baseline finding groups on the reference are genuine spec/implementation divergences (items 1-3 match Schemathesis findings; item 4 is arguably a spec omission).
- PROVISIONAL: "detected" for a, b, d, e means a fault-specific finding text appears that is absent on the reference; no human check.
Rater columns: none.

## Files
- `README.md`, `*_v2.log`
- `task1/summary.json`, `task1/driveby_<variant>_{auth,noauth}.json`
- `task2/summary.json` and per-run reports
- `g4/summary.json`, `g4/*_{auth,noauth}.json`, `g4/baddocs_served_openapi.json` (copy of first run)
- `task3/p006_runs.json`, `task3/p006_*`, `task3/p007_runs.json`, `task3/p007_*_raw.jsonl`, `task3/p007_sweep_runs.jsonl`, `task3/table_task3.md`
- Scripts: `~/development/driveby/tools/revision/runtime-v2/`
