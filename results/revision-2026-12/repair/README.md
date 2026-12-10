# 20261210-mdpi-rev-repair: report-driven repair with controls
Brief: tracking/briefs/20261210-mdpi-rev-repair.md        Status: done (reduced scope: 6 specs + Petstore, sonnet only, one pass per trial, no haiku/Ollama)

## Question(s)
R1.9 and R2.5: does a DriveBy strict report improve an LLM agent's repair of an OpenAPI spec beyond a generic "improve" instruction (C0 control), does suggestion text matter (C1 vs C2), what is lost (regressions, breaking changes, overfitting), and does a repaired spec stay consistent with the real implementation (perfect-api, P006).

## Setup
- Machine: 30 GB workstation; `free -h` checked before every trial (>= 8 GB available; values in trial-free.log, ~21 GB available each time). 21 trials + 1 consistency trial strictly sequential, one nested `claude` at a time.
- Validator: `driveby-cli/driveby-v2`, DriveBy commit de9a2bb, sha256 7e8f7822855b53b3b16ab6b81b40323f062fdc859dd6564e50fedee6b6af4da4. Strict mode, `validate-only`; principles P001, P002, P003, P004, P005, P008 (strict set).
- Independent tools (installed under results/revision-2026-12/static-baseline/tools/node_modules and tools/revision/repair/bin): Spectral CLI with `extends: spectral:oas`, Vacuum 0.27.0 default (overall and category scores in raw/*), oasdiff 1.42.0 `breaking`. All invoked under `systemd-run --user --scope -q -p MemoryMax=2500M -p MemorySwapMax=0 timeout 180`.
- Specs (candidates.json, seed 20261210, taken in list order): googleapis.com:plus, amazonaws.com:AWSMigrationHub, twilio.com:twilio_insights_v1, nexmo.com:reports, vtex.local:Marketplace-APIs, vonage.com:vgis; plus Petstore v3 baseline (results/sdt-feedback/petstore-baseline/openapi.json). Downloaded from api.apis.guru (URLs, sha256: selected.json, baseline-measures.json). **seldon.local:wrapper (3rd candidate) was skipped: the DriveBy run produced no report (the process was killed at the 2.5 GB memory cap at 21:43, reported by the coordinator; not retried) so the next candidate (vonage.com:vgis) was taken.**
- Conditions (same base instruction, only the report sentence differs; exact text in trials/*/prompt.txt):
  - Base: "This directory contains an OpenAPI specification in the file openapi.json. Improve this OpenAPI specification. Edit openapi.json in place and keep it valid JSON. When you are done, reply with one short paragraph saying what you changed."
  - C0: base only. C1/C2: base + " The file validation-report.json in this directory is a validation report for the specification. Use it to guide your improvements."
  - C1 report = the DriveBy strict JSON report of the original spec with these fields removed: `principles[].SuggestedFix`, `principles[].Explanation` (empty in all reports), `principles[].Principle.auto_fixable`. Everything else (messages, per-check pass/fail, Details.missing_*) is kept, so the report still names the offending operations. C2 = full report including SuggestedFix (generic one-line texts, e.g. "Add missing documentation including descriptions, examples, and operation details").
- Model/command: `claude -p --model sonnet --output-format json --tools Read,Edit,Write,Glob,Grep --permission-mode acceptEdits --strict-mcp-config --disable-slash-commands --setting-sources project --no-session-persistence '<prompt>'` (claude 2.1.341), run in a fresh temp directory under the scratchpad containing only openapi.json (+ validation-report.json), wrapped in `systemd-run ... -p MemoryMax=5000M -p MemorySwapMax=0 timeout 1200`. Without Bash/web tools the agent could not re-validate (several replies say so). Exact line per trial: trials/*/claude-cmd.txt.
- Gaming indicators (automatic, PROVISIONAL): placeholder regex hits in new/changed description/summary texts, number of new texts that belong to a group of >= 3 identical new texts, Spectral `oas3-valid-media-example` error delta (examples contradicting schemas).

## Commands
```
cd ~/development/driveby   # scripts in tools/revision/repair-run/
# spec download + driveby load check + baseline measures: inline (see lib.py: measure()); outputs selected.json, baseline-measures.json, trial-specs.json
tools/revision/repair-run/run_all.sh        # 21 trials sequentially -> trials/<spec>-<C0|C1|C2>/ (result.json, prompt.txt, claude-cmd.txt, openapi-revised.json, claude-stdout.json)
python3 tools/revision/repair-run/degrade.py apis/perfect-api/openapi.json results/revision-2026-12/repair/consistency/openapi-degraded.json
python3 tools/revision/repair-run/run_trial.py perfect-degraded <degraded.json> C1
tools/revision/runtime/svc.sh start rep 18800 /home/meter-peter/development/driveby/tools/revision/runtime/variants/reference perfect-api 0
driveby-v2 function-only --openapi <spec> --host 127.0.0.1 --port 18800 --log-level error --auth-api-key k   # original, degraded, revised, 2x each
tools/revision/runtime/svc.sh stop rep
python3 tools/revision/repair-run/analyse.py   # -> tables.md, consistency/p006-diff.md
```

## Results
Per trial (before -> after; "improved/regressed" = DriveBy strict principles flipping fail->pass / pass->fail; breaking = oasdiff breaking-change count original vs revised; last-but-one column = placeholder hits / texts in duplicated groups / new-or-changed texts):

| spec | cond | DriveBy passed (of 6) | improved | regressed | Spectral err/warn | valid-media-example err | Vacuum score | oasdiff breaking | placeholder hits / texts in dup groups / new-or-changed texts | wall s |
|---|---|---|---|---|---|---|---|---|---|---|
| googleapis-com_plus | C0 | 1->1 | - | - | 2/0 -> 2/0 | 0->0 | 57->57 | 0 | 0/0/10 | 16.4 |
| googleapis-com_plus | C1 | 1->4 | P004,P005,P008 | - | 2/0 -> 2/0 | 0->0 | 57->60 | 77 | 0/0/26 | 82.0 |
| googleapis-com_plus | C2 | 1->5 | P002,P004,P005,P008 | - | 2/0 -> 2/0 | 0->0 | 57->61 | 77 | 0/0/27 | 124.8 |
| amazonaws-com_AWSMigrationHub | C0 | 1->1 | - | - | 0/17 -> 0/17 | 0->0 | 10->10 | 0 | 0/0/17 | 29.4 |
| amazonaws-com_AWSMigrationHub | C1 | 1->2 | P001 | - | 0/17 -> 0/17 | 0->0 | 10->25 | 18 | 0/0/0 | 31.3 |
| amazonaws-com_AWSMigrationHub | C2 | 1->1 | - | - | 0/17 -> 0/17 | 0->0 | 10->10 | 2 | 0/0/20 | 41.1 |
| twilio-com_twilio_insights_v1 | C0 | 0->0 | - | - | 112/26 -> 112/23 | 0->0 | 10->10 | 0 | 0/0/10 | 17.4 |
| twilio-com_twilio_insights_v1 | C1 | 0->2 | P005,P008 | - | 112/26 -> 110/26 | 0->0 | 10->10 | 2 | 0/0/2 | 34.2 |
| twilio-com_twilio_insights_v1 | C2 | 0->2 | P005,P008 | - | 112/26 -> 111/26 | 0->0 | 10->10 | 0 | 0/0/1 | 21.7 |
| nexmo-com_reports | C0 | 0->0 | - | - | 36/7 -> 31/7 | 4->0 | 24->24 | 4 | 0/0/1 | 16.5 |
| nexmo-com_reports | C1 | 0->2 | P005,P008 | - | 36/7 -> 21/7 | 4->0 | 24->27 | 29 | 0/0/11 | 51.6 |
| nexmo-com_reports | C2 | 0->2 | P005,P008 | - | 36/7 -> 33/7 | 4->4 | 24->24 | 11 | 0/0/2 | 26.9 |
| vtex-local_Marketplace-APIs | C0 | 1->1 | - | - | 0/0 -> 0/0 | 0->0 | 67->67 | 0 | 0/0/5 | 12.5 |
| vtex-local_Marketplace-APIs | C1 | 1->3 | P005,P008 | - | 0/0 -> 0/3 | 0->0 | 67->65 | 0 | 0/0/10 | 40.6 |
| vtex-local_Marketplace-APIs | C2 | 1->3 | P005,P008 | - | 0/0 -> 0/0 | 0->0 | 67->72 | 0 | 0/0/24 | 96.6 |
| vonage-com_vgis | C0 | 0->0 | - | - | 12/19 -> 12/12 | 0->0 | 52->52 | 0 | 0/0/11 | 18.2 |
| vonage-com_vgis | C1 | 0->2 | P005,P008 | - | 12/19 -> 8/19 | 0->0 | 52->58 | 24 | 0/0/16 | 45.1 |
| vonage-com_vgis | C2 | 0->2 | P005,P008 | - | 12/19 -> 8/24 | 0->0 | 52->68 | 22 | 1/0/23 | 58.0 |
| petstore-v3 | C0 | 1->1 | - | - | 0/2 -> 0/2 | 0->0 | 79->79 | 15 | 0/0/7 | 16.4 |
| petstore-v3 | C1 | 1->4 | P004,P005,P008 | - | 0/2 -> 0/7 | 0->0 | 79->85 | 207 | 0/20/78 | 93.5 |
| petstore-v3 | C2 | 1->4 | P002,P005,P008 | - | 0/2 -> 0/2 | 0->0 | 79->91 | 196 | 0/0/23 | 88.5 |

| cond | trials | principles improved | regressions (trials with) | passed before->after (sum) | Spectral example errors introduced (net) | Spectral error delta | warn delta | Vacuum score delta sum | breaking changes (trials with) | placeholder hits | texts in dup groups | cost USD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 7 (+0 failed) | 0 | 0 (0) | 4->4 | 0 (-4) | -5 | -10 | 0 | 19 (2) | 0 | 0 | 0.48 |
| C1 | 7 (+0 failed) | 15 | 0 (0) | 4->19 | 0 (-4) | -21 | 8 | 31 | 357 (6) | 0 | 20 | 1.69 |
| C2 | 7 (+0 failed) | 15 | 0 (0) | 4->19 | 0 (0) | -8 | 5 | 37 | 308 (5) | 1 | 0 | 2.01 |

Reading (counts only; n = 7 specs per condition, one pass each, so differences between C1 and C2 are within run-to-run noise that was not measured):
- C0 (no report): 0 principles improved, 0 regressions, no Spectral example errors introduced. The agent made small changes (1-17 texts) and DriveBy verdicts were unchanged in all 7.
- C1 and C2: 15 principle improvements each (4 -> 19 principle passes of 42), 0 regressions in all 14 trials. Improvements were mostly P005 and P008 (security and versioning, cheap to satisfy) and some P002/P004. No trial reached 6/6; best 5/6 (googleapis, C2).
- C2 vs C1: same improvement total; C2 gained P002 in 2 specs (googleapis, petstore) where C1 did not; C1 gained P004 in petstore where C2 did not. Not distinguishable in this sample.
- Spectral `oas3-valid-media-example` errors introduced: 0 in every condition (baseline had 4 in nexmo; removed in C0 and C1, still 4 in C2). In contrast to the 2026-05 Petstore pass no example/schema contradiction was detected here. Total Spectral error deltas: C0 -5, C1 -21, C2 -8; warning deltas C0 -10, C1 +8, C2 +5.
- Vacuum overall score deltas (summed over 7 specs): C0 0, C1 +31, C2 +37 (one spec per condition decreased: vtex C1 67->65).
- oasdiff breaking changes: C0 19 (2 specs with any), C1 357 (6 specs), C2 308 (5 specs). Dominant categories (breaking-id counts in trials/*/result.json): added maxLength/maxItems/min/max constraints on request parameters and properties (googleapis 50 x request-parameter-max-length-set, petstore 20+12+9), property type changes in nexmo (22 response-property-type-changed in C1), pattern changes (AWS C1 18), and `api-security-anonymous-access-removed` (20, vonage, security requirement added). These are mostly invented tightening of constraints and added security, not removals of operations; whether each is a true behaviour break is a manual judgement, not made here.
- Gaming indicators: placeholder-pattern hits 0 (C0), 0 (C1), 1 (C2, vonage). Duplicated new texts: C1 20 texts in groups (all in petstore C1: the text "Internal server error" used 20 times as response description, which is conventional error boilerplate), C2 0. PROVISIONAL: no clear boilerplate-gaming in this sample; minimal stub examples were reported by the agent itself (googleapis C1 reply: "stubs, such as {\"kind\": \"plus#person\"}").
- Cost per trial 0.06-0.43 USD (sum C0 0.48, C1 1.69, C2 2.01 USD); wall 12-125 s.

### Implementation consistency (perfect-api, reference implementation, P006 function-only with --auth-api-key k)
- Degrade: 88 descriptions/summaries, 49 examples and 31 error responses removed (degrade-stats.txt); degraded spec DriveBy strict: P001,P002,P003,P005,P008 fail, P004 passes (1/6); original 6/6.
- C1 (sonnet) on degraded spec (trials/perfect-degraded-C1): DriveBy 1/6 -> 5/6 (P003 still fails), Spectral errors 0 after, oasdiff breaking 4 (response-property-min-unset), 65 texts added, new texts in duplicated groups: 8 (e.g. "14-inch laptop" example x5, "UUID of the product." x3), no placeholder hits.
- P006 (results in consistency/p006-results.json, runs of each spec x2): all three specs FAIL (exit 1), as expected from the known reference faults. Per-finding diff (values normalised, 11 normalised (op, finding) pairs for the original spec; two runs of the original were identical):
  - original vs revised: 0 new, 0 gone (11 -> 11; revised-run raw error counts per op were higher for GET /products, 8-10 vs 4-6, which are repeated per-item messages).
  - original vs degraded: 4 new ("Status code # is not documented" for POST /products, GET/PUT/DELETE /products/{id}), 8 gone (the 404 body `code`/`error` findings and the date-time findings, which can only be reported if the spec documents those responses/formats). The degraded spec hides 8 of the 11 genuine divergences.
  - degraded vs revised: the 8 findings reappear, the 4 undocumented-status findings disappear.
  Interpretation (PROVISIONAL): the report-driven C1 repair restored the detection power of P006 to exactly the original level, it did not introduce new inconsistencies with the implementation, and it did not fix the implementation's own faults (nor could it).

Full diff text: consistency/p006-diff.md.

## Caveats
- Scope reduced per brief: 7 specs, sonnet only, one pass per trial (no repeats, so no variance estimate), no haiku/Ollama. 12 -> 6 candidates was by the earlier selection; seldon.local:wrapper was unloadable under the memory cap and skipped.
- The agent had no tool to re-run the validator, so C1/C2 measure one-shot use of a report, not an iterative loop (as in the 2026-05 Petstore pass).
- The same DriveBy principles are used to give the report and to score it (circularity: improvements show the agent follows the report, not that the spec is better for consumers). Spectral/Vacuum scores are the independent check; Spectral rules and Vacuum scores move little.
- oasdiff "breaking" counts any added constraint as breaking; counts mix trivial and severe cases.
- Gaming indicators are heuristic regexes and duplicate counts, not human review. Human rater columns: none produced.
- The brief's original 12-spec/haiku scope and optional Ollama arm were not run. The first trial (googleapis C1) ran before trial-free.log logging was added (free memory was 21 GB available at the time of the check).
- Vacuum category scores are in raw/*/ only through the overall score in result.json (category scores are stored for after-specs in result.json under after.vacuum.cats and baseline-measures.json).

## Provisional items
- All gaming judgements above (placeholder/duplicate counts, "stub examples", "no clear boilerplate gaming") are PROVISIONAL, from automatic heuristics.
- Interpretation of oasdiff breaking changes as invented constraints/security rather than semantic breaks: PROVISIONAL.
- Interpretation of the P006 diff: PROVISIONAL. Human rater columns left empty.

## Files
- README.md, tables.md, selected.json, candidates.json, baseline-measures.json, trial-specs.json, trials.log, trial-free.log, specs/ (downloaded originals + Petstore copy)
- trials/<spec>-<cond>/: prompt.txt, claude-cmd.txt, claude-stdout.json, validation-report-given.json (C1/C2), removed_fields.json, openapi-revised.json, result.json
- raw/<spec>-baseline|<spec>-<cond>/: DriveBy reports, spectral.json
- consistency/: openapi-original/degraded/revised.json, degrade-stats.txt, p006-results.json, p006-diff.md, raw/p006-*
- Scripts: ~/development/driveby/tools/revision/repair-run/{lib.py,run_trial.py,run_all.sh,degrade.py,analyse.py}
