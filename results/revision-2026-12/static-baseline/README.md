# 20261210-mdpi-rev-static-baseline: static head-to-head and real-world spec changes
Brief: tracking/briefs/20261210-mdpi-rev-static-baseline.md        Status: partial (task 1, task 1b done; task 2 reduced to 30 pairs, no human labels)

## Question(s)
R1.4 / R2.7 (comparison with existing linters, composed baseline) and R1.5 / R2.2 (defects not designed by us). Task 1 (static head-to-head on the existing mutation suite), task 1b (independent measure of the Petstore repair experiment, paper Table tab:eval-feedback), task 2 (30 consecutive real version pairs from APIs.guru history).

## Setup
- Machine: 30 GB workstation, no containers. Resumed run after OOM crash; reduced budget (~75 min). All tool calls (final reruns of task 2 only, see Caveats) run under `systemd-run --user --scope -p MemoryMax=2500M -p MemorySwapMax=0 timeout 180`, one at a time. Task 1 and 1b ran BEFORE the coordinator's cap instruction (uncapped, sequential, no memory problem observed; peak not measured).
- Tools: Spectral CLI 6.x (`@stoplight/spectral-cli ^6.17.1`, ruleset `spectral-oas.yaml` = `extends: spectral:oas`), Vacuum 0.27.0 (default recommended ruleset; `-z` hard mode as supplementary only), DriveBy `driveby-cli/driveby` (dev build, commit unknown) `validate-only --validation-mode strict`. Local install in `tools/` (npm).
- Inputs (read-only, reused): `results/per-check-injection/{_baseline,p0xx-*,_combo_*}/openapi.json` (the exact mutated specs of the earlier controlled experiment; the 4 combinations are 3 evaluated + `_combo_pair_86608`, which the loader rejected earlier), `apis/{bad-docs,no-auth,broken,slow,perfect}-api/openapi.json` (5 suite specs). Baseline = `per-check-injection/_baseline` (OpenAPI 3.1.0).
- Gate definitions: DriveBy = strict-mode exit code; Spectral/Vacuum/composed = any error-severity finding (composed = Spectral OR Vacuum). Latency = median of 3 wall-clock runs per tool and input, including process start-up (node start-up dominates Spectral); another light experiment was running concurrently, so absolute latencies are indicative only.
- Mutation to rule mapping (conservative, in `tools/revision/static-baseline/run_static.py` `MAP`; it was written in the earlier, interrupted attempt, before the full result set existed; the first two raw outputs (baseline, duplicate-opid) existed at that time). "Detected" for a lint tool = number of findings of the mapped rules strictly increases vs. that tool's own baseline run; empty list = no rule with that intent exists in the tool's default ruleset, so non-detection is by construction. DriveBy "detected" = the targeted principle(s) flip pass to fail (all of them for combinations); a spec the loader rejects is "n/a".

| mutation | rules counted (Spectral oas / Vacuum default) |
|---|---|
| p001-duplicate-opid | operation-operationId-unique |
| p001-invalid-method | oas3-schema, oas3-schema-check |
| p002-strip-descriptions | operation-description, component-description, operation-summary, info-description |
| p002-strip-examples | oas3-missing-example |
| p002-strip-contact | info-contact, info-license |
| p003-strip-4xx-5xx | operation-4xx-response, owasp-define-error-responses-401/-500, owasp-define-error-validation |
| p003-strip-shared-responses, p005-strip-global-security, p005-strip-op-security, p008-invalid-version, p008-strip-strategy-doc | none (no counterpart) |
| p004-untype-request-bodies | oas-missing-type |
| p004-strip-constraints | owasp-string-restricted, owasp-integer-limit, owasp-integer-format (only in Vacuum hard mode, not in the default ruleset) |
| p005-strip-security-schemes | oas3-operation-security-defined |
| p009-strip-param-examples | oas3-missing-example |
| combinations | union of the member mutations' rules |

p005-strip-op-security contains no real defect (global security intact) and is excluded from the 14-mutation denominator. DriveBy has no P009 principle, so p009 is counted as not detected (as in the earlier experiment).

## Commands
```
cd ~/development/driveby
python3 tools/revision/static-baseline/run_static.py       # task 1 (24 inputs; N_RUNS=3)
python3 tools/revision/static-baseline/run_perfect.py       # adds apis/perfect-api (5th suite spec)
python3 tools/revision/static-baseline/analyse_task1.py     # -> task1-tables.md
python3 tools/revision/static-baseline/run_petstore.py      # task 1b -> petstore-results.json
git clone --bare --filter=blob:none --single-branch https://github.com/APIs-guru/openapi-directory results/revision-2026-12/static-baseline/task2-work/repo.git
git -C <repo.git> log --no-renames --name-status --format='C %H %ad' --date=short HEAD > task2-work/hist.txt
python3 tools/revision/static-baseline/task2_select.py       # 30 pairs, seed 42, <=1 per provider, blobs < 1.5 MB
python3 tools/revision/static-baseline/task2_run.py          # runs tools on old/new -> task2-labelling.csv, task2-results.json
```
(task 2 specs are YAML; DriveBy only reads JSON, so they were converted with PyYAML for DriveBy; Spectral/Vacuum read the YAML.)

## Results
### Task 1 headline (14 real-defect single mutations)
| tool | detected (mapped) |
|---|---|
| DriveBy strict | 12/14 (misses: p009 param examples; p004-strip-constraints rejected by loader = n/a, counted as not detected) |
| Spectral (spectral:oas) | 5/14 |
| Vacuum (default) | 6/14 |
| Composed Spectral+Vacuum | 7/14 |

Combinations: DriveBy 3/3 evaluable (1 loader rejection, `_combo_pair_86608`); Spectral 3/4, Vacuum 3/4, composed 3/4 (the miss is the p004-strip-constraints/p008 pair, the same two defects as above). Counts follow from Table A (the final tallies in the script output line are the authoritative numbers).

False positives on baseline (spec on which DriveBy passes 6/6): Spectral 14 error + 15 warning findings; the errors are `oas3-schema`, `oas3-valid-schema-example`, `oas3-valid-media-example` and all concern `exclusiveMinimum` given as a boolean in an OpenAPI 3.1.0 document (genuine 3.0-vs-3.1 schema inconsistency, which DriveBy's P001 does not flag). Vacuum default: 0 errors, 26 warnings, 53 info. So the composed error gate rejects the baseline (and all 4 working suite specs incl. perfect-api) because of Spectral's 14 errors; Vacuum alone gates clean on baseline. Whether these 14 are "false positives" depends on the reference: they are real schema issues, but they are not the defects injected. The error-severity gate is therefore not discriminative on this suite (gate = FAIL on nearly all inputs); the mapped criterion is the one that carries information.

Median latency over inputs (ms): DriveBy 13.5, Spectral 884, Vacuum 58, composed ~940.

Suite specs: `bad-docs-api` has no `openapi`/`swagger` key; DriveBy rejects it, Vacuum fails, Spectral gives 1 `unrecognized-format` warning, so its "pass" composed gate in Table B is an artefact of tool failure, not a clean verdict. `perfect-api`: DriveBy 6/6; composed gate FAIL (same Spectral errors).

### Table A and B, baseline findings (generated: task1-tables.md)

#### Table A: mutations and combinations (detected yes/no, mapped rules | looser: number of new findings vs. own baseline)

| input | DriveBy mapped | DriveBy new failed checks | Spectral mapped | Spectral new findings | Vacuum mapped | Vacuum new findings | Composed S+V mapped | Spectral err | Vacuum err |
|---|---|---|---|---|---|---|---|---|---|
| p001-duplicate-opid | yes | 2 | yes | 1 | yes | 1 | yes | 15 | 1 |
| p001-invalid-method | yes | 1 | yes | 1 | yes | 1 | yes | 15 | 1 |
| p002-strip-descriptions | yes | 5 | yes | 9 | yes | 16 | yes | 14 | 0 |
| p002-strip-examples | yes | 1 | no | 0 | yes | 54 | yes | 3 | 0 |
| p002-strip-contact | yes | 2 | yes | 1 | no | 0 | yes | 14 | 0 |
| p003-strip-4xx-5xx | yes | 2 | no | 0 | no | 0 | no | 14 | 0 |
| p003-strip-shared-responses | yes | 1 | no | 0 | no | 0 | no | 14 | 0 |
| p004-untype-request-bodies | yes | 1 | no | 0 | yes | 1 | yes | 14 | 0 |
| p004-strip-constraints | n/a (loader rejected) | n/a | no | 0 | no | 0 | no | 14 | 0 |
| p005-strip-security-schemes | yes | 2 | yes | 18 | yes | 18 | yes | 14 | 18 |
| p005-strip-global-security | yes | 2 | no | 0 | no | 0 | no | 14 | 0 |
| p005-strip-op-security | no | 0 | no | 0 | no | 0 | no | 14 | 0 |
| p008-invalid-version | yes | 1 | no | 0 | no | 0 | no | 14 | 0 |
| p008-strip-strategy-doc | yes | 1 | no | 0 | no | 0 | no | 14 | 0 |
| p009-strip-param-examples | no | 0 | no | 0 | no | 0 | no | 14 | 0 |
| _combo_pair_43809 | yes | 2 | yes | 1 | yes | 50 | yes | 4 | 1 |
| _combo_pair_62087 | yes | 4 | yes | 1 | yes | 1 | yes | 15 | 1 |
| _combo_triple_80445 | yes | 9 | yes | 27 | yes | 34 | yes | 14 | 18 |
| _combo_pair_86608 | n/a (loader rejected) | n/a | no | 0 | no | 0 | no | 14 | 0 |

Single mutations with a real defect (14, excluding p005-strip-op-security): detected yes/total: db 12/14; sp 5/14; va 6/14; co 7/14

#### Table B: gate verdicts (error-severity gate; DriveBy = strict exit code) and median latency of 3 runs (ms)

| input | DriveBy passed/6 | DriveBy exit | Spectral err | Vacuum err | composed gate | lat DriveBy | lat Spectral | lat Vacuum | lat composed (S+V) |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 6/6 | 0/passed | 14 | 0 | FAIL | 12.0 | 698.7 | 43.4 | 742.1 |
| p001-duplicate-opid | 5/6 | 1/failed | 15 | 1 | FAIL | 11.5 | 809.7 | 51.2 | 860.9 |
| p001-invalid-method | 5/6 | 1/failed | 15 | 1 | FAIL | 9.7 | 822.9 | 50.2 | 873.1 |
| p002-strip-descriptions | 4/6 | 1/failed | 14 | 0 | FAIL | 17.6 | 1469.2 | 92.4 | 1561.6 |
| p002-strip-examples | 5/6 | 1/failed | 3 | 0 | FAIL | 19.3 | 1236.5 | 71.2 | 1307.7 |
| p002-strip-contact | 5/6 | 1/failed | 14 | 0 | FAIL | 77.7 | 2081.3 | 99.6 | 2180.9 |
| p003-strip-4xx-5xx | 5/6 | 1/failed | 14 | 0 | FAIL | 13.3 | 1545.9 | 87.9 | 1633.8 |
| p003-strip-shared-responses | 5/6 | 1/failed | 14 | 0 | FAIL | 19.4 | 2106.8 | 106.7 | 2213.5 |
| p004-untype-request-bodies | 5/6 | 1/failed | 14 | 0 | FAIL | 22.6 | 1470.0 | 85.9 | 1555.9 |
| p004-strip-constraints | n/a/n/a | 2/ | 14 | 0 | FAIL | 23.6 | 1428.1 | 97.0 | 1525.1 |
| p005-strip-security-schemes | 5/6 | 1/failed | 14 | 18 | FAIL | 16.8 | 1328.8 | 85.6 | 1414.4 |
| p005-strip-global-security | 5/6 | 1/failed | 14 | 0 | FAIL | 13.4 | 903.1 | 56.9 | 960.0 |
| p005-strip-op-security | 6/6 | 0/passed | 14 | 0 | FAIL | 16.2 | 1037.7 | 60.1 | 1097.8 |
| p008-invalid-version | 5/6 | 0/passed | 14 | 0 | FAIL | 11.6 | 909.8 | 58.1 | 967.9 |
| p008-strip-strategy-doc | 5/6 | 0/passed | 14 | 0 | FAIL | 13.7 | 873.6 | 58.7 | 932.3 |
| p009-strip-param-examples | 6/6 | 0/passed | 14 | 0 | FAIL | 14.5 | 884.0 | 52.0 | 936.0 |
| _combo_pair_43809 | 4/6 | 1/failed | 4 | 1 | FAIL | 11.7 | 760.7 | 44.7 | 805.4 |
| _combo_pair_62087 | 4/6 | 1/failed | 15 | 1 | FAIL | 10.6 | 800.5 | 50.1 | 850.6 |
| _combo_triple_80445 | 2/6 | 1/failed | 14 | 18 | FAIL | 9.4 | 783.4 | 50.4 | 833.8 |
| _combo_pair_86608 | n/a/n/a | 2/ | 14 | 0 | FAIL | 13.8 | 873.9 | 62.1 | 936.0 |
| suite-bad-docs-api | n/a/n/a | 1/ | 0 | n/a | pass | 4.0 | 809.7 | 20.5 | 830.2 |
| suite-no-auth-api | 5/6 | 1/failed | 14 | 0 | FAIL | 13.5 | 935.9 | 52.9 | 988.8 |
| suite-broken-api | 6/6 | 0/passed | 14 | 0 | FAIL | 13.2 | 882.9 | 52.1 | 935.0 |
| suite-slow-api | 6/6 | 0/passed | 14 | 0 | FAIL | 14.1 | 870.5 | 59.1 | 929.6 |
| suite-perfect-api | 6/6 | 0/passed | 14 | 0 | FAIL | 11.9 | 697.6 | 44.2 | 741.8 |

Median over inputs of median latency (ms): driveby 13.5, spectral 884.0, vacuum 58.1, vacuum_hard 58.9

#### Table C: baseline findings per tool (false positives on the defect-free control)

- spectral: 29 findings, by severity {'warn': 15, 'error': 14}; error-severity rules: oas3-schema, oas3-valid-media-example, oas3-valid-schema-example
- vacuum: 79 findings, by severity {'warn': 26, 'info': 53}; error-severity rules: 
- vacuum_hard: 142 findings, by severity {'warn': 38, 'error': 51, 'info': 53}; error-severity rules: owasp-integer-format, owasp-integer-limit, owasp-jwt-best-practices, owasp-rate-limit, owasp-string-restricted
- driveby: 6/6 principles pass, status passed

### Task 1b: Petstore v3 before/after the agent revision (paper tab:eval-feedback)
Files: `results/sdt-feedback/petstore-baseline/openapi.json` and `petstore-revised/openapi.json` (both located). DriveBy strict (from the archived reports): 1/6 -> 4/6.

| measure | baseline | revised |
|---|---|---|
| Spectral (spectral:oas) findings | 2 warn (oas3-unused-component), 0 error | 4 warn (unused-component) + **23 error** (all `oas3-valid-media-example`) |
| Vacuum default findings | 54 warn, 48 info, 0 error | 29 warn, 14 info, 0 error |
| Vacuum quality score (overallScore, 0-100) | 79 | 89 |
| Vacuum hard mode (supplementary) | 119 warn, 60 info, 101 error | 50 warn, 16 info, 42 error |
| Vacuum category scores (Descriptions / Examples / Operations / Schemas) | 40 / 66 / 96 / 98 | 68 / 52 / 91 / 91 |

Reading (observed, not adjudicated): Vacuum's score and warning count improve (+10; Descriptions 40 to 68), agreeing in direction with DriveBy's 1/6 to 4/6. Spectral reports the revision as worse: 23 new example-validity errors, i.e. the agent's added examples do not validate against their schemas (Vacuum's Examples score also drops 66 to 52); DriveBy's P002 passes because it only checks that examples exist. This is independent evidence that the revision both improved documentation and introduced invalid examples that DriveBy does not see. I did not inspect the 23 examples by hand.

### Task 2: 30 real version pairs (reduced scope)
- Source: APIs-guru/openapi-directory, bare partial clone (`--filter=blob:none`, 19 MB; HEAD f04b8d0bcd39, 4279 commits). Pairs = two consecutive commits that modify the same `APIs/<provider>/**/openapi.yaml` (all OpenAPI 3.x), random seed 42, at most one pair per provider, blobs < 1.5 MB, 30 different providers (355 had >= 2 revisions). Pair metadata with commit hashes: `task2-work/pairs.json`; specs: `task2-work/pairs/*/{old,new}.yaml`.
- Tool outcomes: DriveBy produced a report for 24/30 pairs (both versions); 6 pairs give no DriveBy result (pair02 loader error: OAuthFlow.scopes type; pair21 kin-openapi circular-reference bug; pair07, 10, 16, 28: loader succeeded but no report was produced, cause not diagnosed, possibly crash/timeout under the 2.5 GB / 180 s cap). Spectral and Vacuum ran on all 30 (60 files).
- Pairs whose result changes: DriveBy flags a newly failing check in 5 pairs (pair01, 15, 17, 18, 24); Spectral new error findings in 2 (pair15: 3, pair24: 1; all `oas3-valid-*-example`); Vacuum new error in 1 (pair01, `info-description`); Vacuum score changes in 4 pairs (pair01 -15, pair05 -2, pair15 -32, pair18 -8). DriveBy's principle count (passed/6) did not change in any of the 24 pairs. 15 of 30 pairs have no structural difference between the parsed old and new documents (formatting/ordering only), so they cannot show a change. No tool flags anything in 25 pairs.
- Provisional precision (PROVISIONAL, agent-proposed, path-overlap heuristic; NOT human labels): of the 5 flagged pairs, 3 are `plausible-true-regression` (new finding lies in the region the commit changed: pair01, 15, 24) and 2 `plausible-false-alarm` (pair17: DriveBy flags a new failed check although the parsed documents are identical, so likely a tool non-determinism or ordering artefact to check; pair18: DriveBy flag, no linter finding, 81 changed paths) => provisional precision 3/5 = 60% (n=5, no confidence claim). Recall cannot be estimated (no ground truth for unflagged pairs).
- Labelling sheet: `task2-labelling.csv` (columns `human_label`, `human_note` empty; `proposed_label` PROVISIONAL with justification).

## Caveats
- Small samples, descriptive only. The mapping is conservative and defined by us, and the suite mutations were designed for DriveBy's checks, so the head-to-head favours DriveBy by construction; Spectral/Vacuum have rules for other defect classes the suite does not contain. Counting a lint rule as "detected" when its count increases can be fooled by unrelated changes, and `oas3-missing-example`-style rules fire very widely (e.g. 54 new Vacuum findings for strip-examples).
- Vacuum hard mode (OWASP rules) was only run as supplementary; `p004-strip-constraints` counts as detected only there (not tabulated per mutation).
- DriveBy rejects the p004-strip-constraints and `_combo_pair_86608` specs in the loader (known from the earlier experiment); counted as not detected here.
- N_RUNS = 3 (brief asked 5 for task 1 but the reduced-scope message said 3). Latencies include process start-up and were measured while another job was running.
- Memory cap (2.5 GB, 180 s) applied only to the task 2 reruns and the final run_static.py edit; task 1/1b were run uncapped before the instruction arrived. The first (uncapped) start of task 2 was aborted after my own shell was killed by a `pkill`; task2_run.py was rerun from scratch under the cap. No cap or timeout hit was individually recorded for task 2, which is why 4 DriveBy no-report cases are undiagnosed.
- Task 2 is far below the planned 30-60 pairs of well-diversified providers: the sample is random per provider, not curated; all pairs are 2020-2023 revisions in the directory history (tvmaze pair17 shows DriveBy output changing on structurally identical input, to be investigated). The "attributable" heuristic for DriveBy flags was not computed (column empty); the proposed labels for pairs 15/24 rely on Spectral's path overlap.
- Not done: the optional external smell taxonomy, the "notes for the novelty argument" (item 3 of the brief) beyond the observations above: DriveBy checks without a Spectral/Vacuum default counterpart in this suite (shared error-response components, global security presence, versioning strategy/semver in info, per-check documentation of 4xx/5xx in default Spectral); baseline rules DriveBy lacks: schema/example validity (23 + 14 errors found by Spectral that DriveBy misses), unused components, OWASP rules (hard mode).

## Provisional items
- All `proposed_label` values in `task2-labelling.csv` (25 no-flag, 3 plausible-true-regression, 2 plausible-false-alarm) and the 3/5 provisional precision. Human columns are empty.
- Interpretation of Spectral's baseline errors as genuine 3.1 issues (read from messages, not verified against the OAS 3.1 spec by a person).

## Files
All under `~/development/driveby/results/revision-2026-12/static-baseline/`:
- `README.md`, `task1-results.json`, `task1-tables.md`, `petstore-results.json`, `task2-results.json`, `task2-labelling.csv`, `spectral-oas.yaml`
- `raw/task1/<input>/{spectral,vacuum,vacuum_hard}.json, driveby/`; `raw/petstore/*`
- `task2-work/{repo.git (19 MB, deletable), hist.txt, pairs.json, pairs/*}`; `tools/` (npm install with node_modules)
- Scripts in `~/development/driveby/tools/revision/static-baseline/`: run_static.py, run_perfect.py, analyse_task1.py, run_petstore.py, task2_select.py, task2_run.py
