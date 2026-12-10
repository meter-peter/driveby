# 20261210-mdpi-rev-runtime-v3: runtime arms with the corrected DriveBy
Brief: tracking/briefs/20261210-mdpi-rev-runtime-v2.md (same scripts, re-run).    Status: done

## Question(s)
R1.2, R1.3, R1.7, R2.4, R2.6 (G4): detection of conformance faults by P006, repeatability of P006/P007 verdicts, threshold sweep, resource dependencies, and the G4 counterfactual, measured with the corrected implementation.

## Setup
- Scripts: tools/revision/runtime-v3/ (copies of runtime-v2 scripts, output path changed; run_all.sh). Services: tools/revision/runtime/svc.sh (podman/docker, one container per variant, removed afterwards).
- Binary: driveby-cli/driveby-v2.
  - P007 runs, sweep: DriveBy 26c9d8c (P007 success counting fixed; P006 auth probe always runs). commit.txt / binary.sha256.
  - Task 1 (7 fault variants), P006 x30, task 2 (resource dependencies), G4: re-run with de9a2bb (adds: DELETE last on each path). commit-final.txt / binary-final.sha256. Earlier 26c9d8c P006 outputs kept in pre-de9a2bb/.
  - performance.go is identical in 26c9d8c and de9a2bb.
- P006: `function-only` with `--auth-api-key k` (auth) or without (noauth). P007: `load-only`, 10 users, 15 s, P95 <= 200 ms, success >= 99%.
- Sequential; each container memory-light; no parallel experiments.

## Results
### Task 1: conformance faults (7 variants of the reference service, spec = reference spec)
The reference implementation itself fails P006 (auth): 6 of 8 operations, with genuine divergences that Schemathesis also reported (runtime/ arm): date-time values without timezone (GET/POST /products), 404 bodies without the required `error`/`code` (GET/PUT/DELETE /products/{id}), and GET /test/health accepting unauthenticated requests although the spec's global security applies. Detection of a fault = a finding absent from the reference run (findings normalised by removing the offending value):

| variant | fault | new findings vs reference (auth) | detected |
|---|---|---|---|
| a_wrong_type | price as string | price type on GET/POST /products | yes |
| a2_wrong_type_by_id | wrong type only on GET /products/{id} 200 | none (placeholder id -> 404; success path not reached) | no |
| b_missing_field | id/created_at missing | missing required properties on GET/POST /products | yes |
| c_auth_bypass | GET /products accepts no credentials | "Protected operation accepts an unauthenticated request (HTTP 200)" | yes |
| d_auth_500 | 500 instead of 401 without credentials | server error to unauthenticated probe on 7 operations | yes |
| e_content_type | text/plain responses | undeclared Content-Type on GET/POST /products | yes |
| f_value_drift | wrong values, valid schema | none | no (not expressible in the spec) |

P006 v3: 5 of 7. Old DriveBy (runtime/ arm): 0 of 7. Schemathesis (runtime/ arm): 6 of 7.
Without credentials (noauth) the reference PASSES because every protected operation is skipped on 401 (vacuous pass); c and d change the verdict for other reasons.

### Repeatability (30 runs each)
- P006 reference: FAIL 30/30, one verdict pattern (messages differ only by server-generated timestamps). broken-api: FAIL 30/30, one pattern.
- P007 reference: PASS 30/30, P95 median 1.81 ms, success 100% in all runs (old binary: 149/150 = 99.33%, a counting defect). slow-api: FAIL 30/30, P95 median 502.5 ms, success 100%. P50 on slow-api is now 501 ms (old 1.4 ms) because v2 derives valid requests, so the delayed handlers are hit (old binary sent unsubstituted path templates).

### Threshold sweep (P007, 200 ms, 5 repeats per cell, delay variant)
P95 median 1.7 / 102.6 / 199.4 (197 ms) / 200.4 (198 ms) / 202.7 (200 ms) / 302.6 (300 ms) ms; pass 5/5, 5/5, 5/5, 0/5, 0/5, 0/5; success 100% everywhere; 0 of 6 cells flap. task3/ and analyze3.log.

### Task 2: resource dependencies (GET/PUT/DELETE /products/{id})
| condition | GET | PUT | DELETE | P006 |
|---|---|---|---|---|
| reference, ref spec (404 documented) | 404 failed (404 body lacks error/code) | 404 failed | 404 failed | FAIL |
| reference, spec without 404 | 404 warning (undocumented) | 404 warning | 404 warning | FAIL |
| empty store | as reference | | | FAIL |
| seeded (example id exists), 10 runs | 200 (date-time finding) | 200 | 204 | FAIL 10/10, identical |
| seeded + missing field on GET by id, 10 runs | 200, missing id/created_at detected | 200 | 204 | FAIL 10/10, fault detected 10/10 |
With 26c9d8c (sorted order, DELETE first) the seeded resource was deleted before GET/PUT, so the by-id fault was never reached (pre-de9a2bb/). With DELETE last it is detected in 10/10.

### G4 counterfactual (bad-docs spec, served by the bad-docs service)
Same spec against the bad-docs implementation and against the reference implementation: identical result, FAIL 2/8 with auth (date-time on GET /products; GET /test/health unauthenticated). The four operations answered only by 422 are annotated "only a documented error response ... success path was not tested" but pass. Without credentials both PASS with 7 of 8 operations skipped (401) — a vacuous pass.

## Caveats
- "Genuine divergence" of the reference findings is our reading of spec vs implementation (PROVISIONAL until a person confirms; it matches Schemathesis' findings on the same service).
- Schemathesis was not re-run (its results are in runtime/).
- Detection is judged per finding against the reference run, because the reference itself fails.

## Provisional items
Labels "genuine divergence" for the reference findings; "detected" judgements in Task 1.

## Files
task1/, task3/, task2/, g4/, pre-de9a2bb/, *.log, commit*.txt, binary*.sha256
