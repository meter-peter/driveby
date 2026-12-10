# Runtime experiments for the revision (P006 / P007): new faults, resource dependencies, repeatability

Everything here was produced on 2026-12-10 on one machine (Linux 7.1.8, 12 cores, 30 GB RAM), runs strictly sequential. No existing code or results were modified and nothing was committed.
Scripts and generated API variants: `tools/revision/runtime/` (`make_variants.py`, `svc.sh`, `lib.py`, `st.py`, `exp1.py`, `exp2.py`, `exp_g4.py`, `exp3.py`, `exp4.py`, `exp_st_rep.py`, `analyze1.py`, `analyze3.py`). Raw outputs sit next to this README (`task1/`, `task2/`, `g4/`, `task3/`).

## Setup and versions
- DriveBy: `driveby-cli/driveby` as found (built 2026-06-09, `driveby version` = "dev"; repo HEAD d8bfa65, sha256 prefix de3e777013d1a8c0). Not rebuilt. Commands: `function-only` (P006) and `load-only` (P007).
- Services: container `driveby-rt-base` = `python:3.11-slim` + fastapi 0.104.1, uvicorn 0.24.0, pydantic 2.5.0, starlette 0.27.0 (same pins as `apis/perfect-api/Dockerfile`), app code bind-mounted read-only, one uvicorn worker. `apis/broken-api`, `apis/slow-api`, `apis/bad-docs-api` run unmodified in the same image. Every measured run starts from a freshly started container (state of the in-memory store is reset).
- Schemathesis 4.35.3 (venv `tools/revision/runtime/.venv`): `st run <spec> --url ... -H "X-API-Key: k" --seed 42 --max-examples 25 --generation-deterministic --workers 1 --report json` (default checks; in 4.x all checks are on by default; all four phases ran: examples, coverage, fuzzing, stateful).
- DriveBy auth: `--auth-api-key k` (the services accept any non-empty key or bearer token). "noauth" runs omit it.
- Variants (`variants/<name>/perfect-api.py`, spec byte-identical to `apis/perfect-api/openapi.json` unless stated). Handlers are untouched except for c and d; response faults are injected by an ASGI middleware appended to the module, on GET /products (200, array) and POST /products (201, object) unless stated:
  - a_wrong_type: `price` returned as string. a2: same fault, only on GET /products/{id} 200.
  - b_missing_field: `id` and `created_at` removed. 
  - c_auth_bypass: GET /products no longer depends on `verify_auth` (200 without credentials).
  - d_auth_500: `verify_auth` raises 500 instead of 401 when no credentials are given (all protected operations).
  - e_content_type: body unchanged, `Content-Type: text/plain`.
  - f_value_drift: schema-valid but wrong values (name reversed, `in_stock` negated). First version doubled `price`, which overflowed to `Infinity` under fuzzed extreme prices and made Schemathesis flag a schema error; replaced and re-run, the reported result is the corrected variant.
  - g_empty_store, h_seeded (product with the spec's example id seeded), h2 (seeded + `id` removed from GET /products/{id} 200), `delay` (sleep of `DELAY_MS` per request, middleware), `openapi_no404.json` (reference spec with the 404 response removed from GET/PUT/DELETE /products/{id}).

## Task 4 first: what P006/P007 are in the code (facts)
- P006 (`internal/testing/functional.go`) and P007 (`performance.go`) are test runners that build a `PrincipleResult` themselves (`types.CorePrinciples[5]` / `[6]`); they are not `PrincipleChecker` implementations in the registry (`CLAUDE.md` says "Not yet implemented (PrincipleChecker wrapper)"). They run only through `function-only` / `load-only` / `test-only`, not as part of validate modes.
- P006 verdict: pass iff no operation has a status other than `success` or `skipped`. `success` = the returned status code is documented for that operation (any documented code, 404 included); `warning` = undocumented code (counts as failure); 401 without configured auth = `skipped`. Deprecated operations are not tested.
- P006 body check (`ValidateResponseBody`) looks only at application/json: top-level type (object/array) and top-level `required` names; warnings are appended to `errors` but do not change `status`, hence not the verdict. Field types, nested items, formats, headers and Content-Type are not checked.
- P007 verdict: pass iff P95 <= `--max-latency-p95` and success rate >= `--min-success-rate`. "Concurrent users" is a constant open-loop rate of N requests/s (`vegeta.Rate{Freq: N}`), so 10 users x 15 s = 150 requests. Targets are all operations in the spec (deprecated ones included) except DELETE/PATCH, round robin, with literal `{product_id}` in the path and no request body. The success rate is computed as `1 - len(metrics.Errors)/requests`; I believe vegeta's `Errors` is a de-duplicated list of error strings (inferred from the library semantics, not independently counted here). It is consistent with every run showing exactly 149/150 = 99.33% on both reference and slow-api, and with 49/50 = 98% in a 5 s trial (which failed the 99% criterion on the reference). Treat the success-rate criterion as unreliable at low request counts.
- Consequence for the verdict: both are repeatable runners whose verdict is a pure function of a status-code (P006) or two summary statistics (P007); evidence beyond that (schema warnings, headers) is recorded but not decisive.

## Task 1: new conformance faults (P006 vs Schemathesis)
Unit of detection: DriveBy "detected" = verdict fail; "flagged" = op-level warning text only. Schemathesis "detected" = a finding with fault-specific content absent from the reference run (the reference run itself already has 19 findings, see below, so counting new (code,op) pairs alone hides faults that land on an already failing operation; the message-level counts below were taken from the stdout).

| variant | DriveBy P006 verdict (auth) | DriveBy ops flagged | DriveBy, no credentials | Schemathesis detected | Schemathesis evidence |
|---|---|---|---|---|---|
| reference | pass | none | pass | n/a | 19 findings (baseline) |
| a_wrong_type (price: string) | pass | none | pass | yes | `"99.99" is not of type "number"` x2 (0 on reference) |
| a2 wrong type, by-id op | pass | none (op never reaches 200) | pass | yes | same message x1 |
| b_missing_field | pass (not detected) | POST /products: 2 warnings (`id`, `created_at`) in the report, verdict unchanged; GET /products (array) not flagged | pass | yes | `"id" is a required property` x2 (0 on reference) |
| c_auth_bypass | pass (not detected) | none | pass; GET /products changes `skipped/401` to `success/200` (not visible in the verdict) | yes | new finding "API accepts requests without authentication" on GET /products |
| d_auth_500 | pass (not detected) | none | pass; 7 operations change `skipped/401` to `success/500` because 500 is documented for every operation | yes | new "Unexpected response to a request without authentication" on 8 operations |
| e_content_type | pass (not detected) | none | pass | yes | ST105 Undocumented Content-Type on GET /products, POST /products |
| f_value_drift (known negative) | pass | none | pass | no | only the same baseline findings |

- DriveBy P006 verdict was "fail" for 0 of 7 new faults; one (b) leaves a trace in the report. This matches the code reading in Task 4 (and the coordinator's note B): documented status code gives `success` even with schema warnings; body check only top-level required fields; no Content-Type assertion; 401 without auth is `skipped`. On the pre-existing broken-api the third injected bug (wrong schema for GET /products/{id}, 200 with `{"result": ...}`) is likewise only present as 7 "Missing required field" warnings on a `success` operation; the verdict comes only from the two undocumented status codes (418, 200).
- Why a2/a/b are partly invisible to DriveBy even in principle: GET/PUT/DELETE /products/{id} always see 404 (see Task 2), and GET /products returns an array whose items are not inspected.
- Schemathesis on the reference: 19 unique (code, title, operation) findings, stable across 5 repeated fresh runs with the same seed (19/19 identical, 621 test cases each). They are: ST401 (accepts invalid auth / no auth) on 9 operations, because `verify_auth` accepts any non-empty key; ST108 response schema violations on 7 operations (404 bodies are wrapped in `detail`, not matching ErrorResponse; naive `date-time` strings without timezone: 8 occurrences); ST201 schema-violating request accepted (GET /products); ST103 undocumented status code (POST /products, POST /test/echo). These are real divergences between implementation and spec (or permissive auth policy) rather than harness errors, but relative to the paper's "reference passes everything" positive control they are 19 findings versus DriveBy's 0 failures. DriveBy's only trace on the reference is 2 "missing required field" warnings on each of the three {id} operations (same 404 wrapper) with verdict pass.
- With identical seed, finding sets differed slightly between variants on operations unrelated to the fault (three ST401 findings on {id} operations disappeared in b and e); on an unchanged reference they were stable, so this reflects response-dependent behaviour of the checks, not randomness.
- Latency (single run each): DriveBy function-only 14-56 ms wall per run (8 requests); Schemathesis 7.7-14.5 s wall (510-658 generated cases) per run.
- Caveat: Schemathesis was given a valid key; faults were placed on 1-2 operations; one seed, max 25 examples/operation; 7 faults hand-designed with knowledge of both tools' checks.

## Task 2: resource dependencies (R1.3)
Raw: `task2/`. Spec example id `f7cfc49d-...` is substituted into GET/PUT/DELETE /products/{id} by DriveBy (`SubstitutePathParams` takes the parameter example).

| store / spec | verdict | GET / PUT / DELETE {id} outcome |
|---|---|---|
| reference (3 random UUIDs seeded), reference spec | pass | 404 / 404 / 404, all `success` (404 documented) |
| empty store, reference spec | pass | same: 404 x3 `success` |
| empty store, spec without 404 on those ops | FAIL | 3 x `warning` (undocumented 404) |
| reference store, spec without 404 | FAIL | same |
| example id seeded, reference spec (10 runs) | pass 10/10 | DELETE always 204; GET 404 in 10/10, PUT 200 in 2/10, 404 in 8/10 |
| example id seeded, spec without 404 (10 runs) | pass 1/10, fail 9/10 | GET 200 in 1/10; PUT 200 in 4/10 |
| seeded + `id` dropped from GET /products/{id} 200 (10 runs) | pass 10/10 | GET returned 200 with 2 warnings (missing required) in 3/10 runs, otherwise 404 |

Findings:
1. With the spec as written, the unmodified reference does not give a false failure: because the 404 is documented, a missing resource counts as `success`. The effect is a vacuous pass: the 2xx behaviour of the three {id} operations is never exercised, even on the reference (its seeded ids are random UUIDs that never match the example).
2. A false failure appears when the spec does not document the 404 that an absent resource legitimately returns (empty or non-matching store, 3 operations flagged `warning`, verdict fail).
3. Seeding a fixture with the example id makes the 2xx path reachable but the evidence becomes order dependent: operations are visited in Go map order (random), and DELETE removes the fixture, so GET/PUT see 200 or 404 depending on the order. The verdict was fail in 9/10 and pass in 1/10 runs with the no-404 spec for this reason. The verdict is stable only when every outcome is documented.
4. Request sequences (create then use the returned id) are not supported: P006 sends one request per operation, with no data flow between operations. DriveBy does use examples when declared; fixtures must be provisioned outside DriveBy.

## G4 counterfactual (static gating before runtime)
Raw: `g4/`. `apis/bad-docs-api/openapi.json` in the repo is the empty object `{}` (DriveBy refuses it: "missing 'openapi'"), so the "bad-docs spec" used is the spec the bad-docs service itself serves at `/openapi.json` (OpenAPI 3.1, FastAPI-generated, no examples, documented codes only 200/201/204/422, no 401/404), saved as `g4/baddocs_served_openapi.json`.
- bad-docs implementation + served spec: P006 pass (auth). 8 operations: 4 `success` with 2xx (health 200, GET /products 200, POST /tasks 201, POST /test/echo 200) and 4 `success` with 422 (POST /products, PUT/GET/DELETE /products/{id}): placeholder inputs (`test-value` id, generated body with enum value `"example"`) are rejected with the documented 422, so the operations pass without ever exercising the happy path. No failures, no warnings.
- reference implementation + same bad-docs spec: identical result (pass, same 4 operations answered by 422).
- Without credentials the same runs report 7 of 8 `skipped` (401) and pass.
- Reading: with the poorly documented spec P006 does not fail; it degrades to weaker evidence (placeholder-driven 422s). A fail would occur only if the placeholder-rejection status were undocumented (not the case here because FastAPI auto-documents 422). I did not run a variant with 422 removed.

## Task 3: repeatability
P006, 30 fresh runs each (`task3/p006_runs.json`, per-run reports `task3/p006_*`):
- reference: verdict pass 30/30; identical per-operation outcome pattern in 30/30 runs (flip rate 0).
- broken-api: verdict fail 30/30; identical pattern 30/30 (GET /products 418 and POST /products 200 flagged `warning`). Wall time 13-31 ms.
- Order of operations varies between runs (map iteration) but is irrelevant when no operation has side effects on another's outcome (it matters in Task 2).

P007, paper profile (10 users x 15 s, P95 <= 200 ms, success >= 99%), 30 fresh runs each:
- reference: pass 30/30 (flip rate 0). P95 ms median 1.74, IQR [1.70, 1.78], min 1.63, max 3.71. P50 median 1.38; P99 median 2.13 (max 5.61). Success 99.33% in all 30 (149/150).
- slow-api (500 ms in some handlers): fail 30/30 (flip rate 0). P95 median 501.52 ms, IQR [501.43, 501.73], min 501.13, max 501.97. P50 median 1.37 ms (most requests are not delayed; only the P95 tail is), P99 median 502.15. Success 99.33% in all runs.

Sweep (reduced; the requested full grid {5,10,25,50} users x {15,30} s x 5 delays x 3 thresholds was NOT run, per the editor's time limit): only users=10, 15 s, threshold 200 ms, 5 repeats, on the delay variant (every request delayed by the given amount) plus a boundary probe at 197/198 ms. Success is 99.33% everywhere, so the verdict is decided by P95.

| delay ms | n | P95 ms median [min, max] | pass @ 200 ms |
|---|---|---|---|
| 0 | 5 | 1.8 [1.7, 1.8] | 5/5 |
| 100 | 5 | 102.6 [102.5, 103.0] | 5/5 |
| 197 (probe) | 5 | 199.4 [199.3, 199.6] | 5/5 |
| 198 (probe) | 5 | 200.4 [200.3, 200.5] | 0/5 |
| 200 | 5 | 202.7 [202.4, 203.3] | 0/5 |
| 300 | 5 | 302.6 [302.5, 302.7] | 0/5 |

No cell flapped (0 of 6, including the 3 cells within +-20% of the threshold). Observed P95 = delay + about 2.4 to 2.7 ms with a spread under 1 ms in this single-tenant setting, so the flapping window around the threshold is narrower than 1 ms here; the 198 ms cell is already always-fail. Threshold sensitivity is therefore a deterministic offset of ~2.5 ms, not noise, on an idle machine. This says nothing about co-tenancy or a loaded cluster (not tested). Table: `task3/table_task3.md`; per-run rows: `task3/p007_sweep_runs.jsonl`.

## What was cut / not done
- Sweep reduced as above (no 5/25/50 users, no 30 s, thresholds 150/300 not run; 30 s and other thresholds absent). Because of the success-rate computation noted in Task 4, results at 5 users (75 requests) would likely fail the success criterion, but this was not run.
- P007 was run only with the reference spec on perfect-api-based services; throughput limits of the single uvicorn worker were not explored (50 users untested).
- Schemathesis: one seed (plus 5 repeats on the reference), no stateful-link tuning, no auth-less run. Schemathesis latency is wall time of a single run.
- The G4 counterfactual used the served spec because the repository spec file is empty; no variant with undocumented 422.
- Variant faults are hand-designed; detection rates here are 6/7 vs 1/7 flagged (0/7 failed) and say nothing about prevalence.
