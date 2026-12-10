# 20261210-mdpi-rev-corpus (part A): stratified APIs.guru corpus, DriveBy strict
Brief: tracking/briefs/20261210-mdpi-rev-corpus.md        Status: partial (reduced scope; 30 of 185 specs produced no report)

## Question(s)
R1.6, R2.3: do the registry-order-sample findings (50 specs in `results/apisguru-rerun`; the brief says 70) hold on a seeded, one-spec-per-provider sample? How sensitive are the results to severity assignment?

## Setup
- Registry: APIs.guru `list.json` (saved, sha256 in `sample-meta.json`); 443 providers with a 3.x spec, 1521 eligible specs. Seed 20261210. One spec per provider: 150 primary (script `tools/revision/corpus/sample_corpus.py`, run in the earlier attempt; not resampled) plus 35 OpenAPI 3.1 supplement = 185 (`sample.csv`). 2 providers skipped (invalid URL).
- Tool: `driveby-cli/driveby validate-only --validation-mode strict --host example.org` on local copies of the specs (`specs/`), sequential. Principles evaluated in strict mode: P001-P005 (critical), P008 (warning).
- Stratification: version = `openapi` field (3.0.x vs 3.1.0); size terciles of file bytes over all 185 (<= 33741 B small; <= 161406 B medium; larger = large); origin heuristic = `info.x-origin[0]`: "converted" if it has a `converter` field or its format is not `openapi` (i.e. APIs.guru converted it from Swagger 2 / Postman / Google discovery), else "native-3.x". This is a proxy for machine-generated vs hand-written and does NOT identify code-generated specs.
- Commit hash of DriveBy not recorded here (not requested of the earlier attempt); binary path `driveby-cli/driveby`.
- Resource handling: first batch ran under `ulimit -v 6GB`, 120 s timeout. A coordinator warning about memory arrived mid-run; all strict runs had already finished by then. The 8 specs recorded as memory failures were retried once under `systemd-run MemoryMax=5G` and timeout 120 (`reports/retry-noulimit.txt`): 4 hit the cap and were killed (exit 137), 4 died with Go stack overflow. No further DriveBy invocation was made after the warning. Free memory stayed at 20+ GB available.

## Commands
```
cd ~/development/driveby/results/revision-2026-12/corpus
~/development/driveby/tools/revision/corpus/run_strict_resume.sh sample.csv $PWD $PWD/reports      # skips specs already done
python3 -I ~/development/driveby/tools/revision/corpus/analyse_corpus.py                          # writes analysis.json, manual-validation-sheet.csv
```

## Results
### Run outcomes (185 specs)
| Outcome | n |
|---|---:|
| validated | 155 |
| crash: stack overflow | 11 |
| crash: out of memory / resource limit | 8 |
| loader error (spec rejected) | 11 |

By group: primary 127 validated / 11 stack overflow / 8 memory-limit / 4 loader error; 3.1 supplement 28 validated / 7 loader error. Loader error causes (from stderr, 10 of 11 classified by first error line; the 11th was not classified): 5 `cannot unmarshal array into field Schema.type` (3.1 type arrays), 3 `kin-openapi bug found: circular schema reference not handled`, 2 `bad data ... expecting ref to schema object`. By size tercile (validated / failed): small 61/1, medium 53/9, large 41/20; failures are concentrated in large specs. Median size of validated specs 53080 B. All numbers below are over the 155 validated specs (survivor bias: the largest specs are underrepresented).

### Per principle (155 validated), compared with the old registry-order run (n=50)
| Principle | Severity | Pass | Fail | Pass rate | Old (n=50) |
|---|---|---:|---:|---:|---:|
| P001 | critical | 86 | 69 | 55.5% | 46% |
| P002 | critical | 1 | 154 | 0.6% | 0% |
| P003 | critical | 0 | 155 | 0.0% | 0% |
| P004 | critical | 8 | 147 | 5.2% | 12% |
| P005 | critical | 16 | 139 | 10.3% | 26% |
| P008 | warning | 0 | 155 | 0.0% | 0% |

### Per check (pass/fail among reports in which the check is listed; some checks appear only when the principle reports them, so denominators differ)
| Check | Pass | Fail | Rate |
|---|---:|---:|---:|
| P001: Components are valid | 155 | 0 | 100.0% |
| P001: No duplicate operationIds | 155 | 0 | 100.0% |
| P001: Paths are properly defined | 148 | 7 | 95.5% |
| P001: Required info fields (title, version) are present | 155 | 0 | 100.0% |
| P001: Specification structure is valid | 87 | 68 | 56.1% |
| P001: Specification version is present | 155 | 0 | 100.0% |
| P001: Valid HTTP methods used | 155 | 0 | 100.0% |
| P002: API has a general description | 142 | 13 | 91.6% |
| P002: All enums have descriptions | 0 | 24 | 0.0% |
| P002: All operations have clear summaries | 0 | 23 | 0.0% |
| P002: All operations have detailed descriptions | 0 | 54 | 0.0% |
| P002: All operations have unique operationIds | 0 | 47 | 0.0% |
| P002: All parameters have descriptions | 0 | 43 | 0.0% |
| P002: All request/response bodies have examples | 0 | 134 | 0.0% |
| P002: All schemas have descriptions | 0 | 120 | 0.0% |
| P002: Contact information is provided | 88 | 67 | 56.8% |
| P002: License information is provided | 32 | 123 | 20.6% |
| P003: All operations document 4xx error responses | 78 | 70 | 52.7% |
| P003: All operations document 5xx error responses | 39 | 109 | 26.4% |
| P003: Common error responses are defined in components | 4 | 151 | 2.6% |
| P003: Error responses follow consistent format | 134 | 21 | 86.5% |
| P003: Error responses include error codes | 0 | 2 | 0.0% |
| P003: Error responses include error details schema | 29 | 65 | 30.9% |
| P004: All enums have valid values | 154 | 1 | 99.4% |
| P004: All header parameters have schemas | 155 | 0 | 100.0% |
| P004: All numeric fields have min/max values | 63 | 92 | 40.6% |
| P004: All path parameters have schemas | 155 | 0 | 100.0% |
| P004: All query parameters have schemas | 155 | 0 | 100.0% |
| P004: All request bodies have content schemas | 151 | 4 | 97.4% |
| P004: All required fields are marked | 148 | 7 | 95.5% |
| P004: All schemas have appropriate constraints | 155 | 0 | 100.0% |
| P004: All schemas specify data types | 114 | 41 | 73.5% |
| P004: All string fields have length constraints | 11 | 144 | 7.1% |
| P005: API keys are properly described | 100 | 55 | 64.5% |
| P005: Authentication headers are specified | 155 | 0 | 100.0% |
| P005: Global security requirements are set | 40 | 115 | 25.8% |
| P005: OAuth2 scopes are documented | 150 | 5 | 96.8% |
| P005: Operation-level security is defined | 91 | 64 | 58.7% |
| P005: Security requirements are consistent | 155 | 0 | 100.0% |
| P005: Security schemes are defined | 102 | 53 | 65.8% |
| P008: API version is specified | 155 | 0 | 100.0% |
| P008: Breaking changes are documented | 3 | 152 | 1.9% |
| P008: Deprecation notices are present | 146 | 9 | 94.2% |
| P008: Migration guides are referenced | 3 | 152 | 1.9% |
| P008: Version compatibility is specified | 2 | 153 | 1.3% |
| P008: Version follows semantic versioning | 72 | 83 | 46.5% |
| P008: Versioning strategy is documented | 31 | 124 | 20.0% |

### Score distribution (fraction of the 6 principles passed)
Strict: mean 0.119, median 0.167, histogram {'0.0': 51, '0.17': 97, '0.33': 7} (key = score, value = number of specs; no spec passes all six, max 2 of 6).
Lenient (principle counts as passed when at least 80% of its checks pass): mean 0.375, median 0.333, histogram {'0.17': 22, '0.33': 74, '0.5': 57, '0.67': 2}; no spec passes all six.

### Stratification (pass rate per principle; mean strict score; mean lenient score)
Version:

| Stratum | n | P001 | P002 | P003 | P004 | P005 | P008 | strict | lenient |
|---|---:|---|---|---|---|---|---|---:|---:|
| 3.0 | 127 | 58% | 1% | 0% | 2% | 11% | 0% | 0.119 | 0.378 |
| 3.1 | 28 | 43% | 0% | 0% | 21% | 7% | 0% | 0.119 | 0.363 |

Size tercile:

| Stratum | n | P001 | P002 | P003 | P004 | P005 | P008 | strict | lenient |
|---|---:|---|---|---|---|---|---|---:|---:|
| large | 41 | 37% | 0% | 0% | 2% | 12% | 0% | 0.085 | 0.35 |
| medium | 53 | 53% | 0% | 0% | 6% | 15% | 0% | 0.123 | 0.39 |
| small | 61 | 70% | 2% | 0% | 7% | 5% | 0% | 0.139 | 0.38 |

Origin heuristic:

| Stratum | n | P001 | P002 | P003 | P004 | P005 | P008 | strict | lenient |
|---|---:|---|---|---|---|---|---|---:|---:|
| converted | 29 | 72% | 0% | 0% | 0% | 0% | 0% | 0.121 | 0.362 |
| native-3.x | 126 | 52% | 1% | 0% | 6% | 13% | 0% | 0.119 | 0.378 |

Sizes of strata over all 185 specs: {"version": {"3.0": 149, "3.1": 36}, "tercile": {"small": 62, "large": 61, "medium": 62}, "origin": {"native-3.x": 154, "converted": 31}}.

### Old sample vs new
Old (registry-order, first 50 3.x specs; the brief mentions 70 but `apisguru-rerun/summary.json` records 50): P001 46%, P002 0%, P003 0%, P004 12%, P005 26%, P008 0%. New: P001 55.5%, P002 0.6%, P003 0%, P004 5.2%, P005 10.3%, P008 0%. The qualitative picture is the same (P002, P003, P008 essentially never pass); P005 pass rate is lower and P001 higher in the new sample. No significance test was run.

### Severity sensitivity
- Principle pass/fail does not depend on severity: `Passed` is computed per principle; severity only enters the summary counts and the overall status. All 155 reports have status `failed`, exit code 1.
- Gate outcome (gate passes iff all critical principles pass; inferred from reports, since all 155 fail it, the reverse direction was never observed): as shipped (P001-P005 critical) 0/155 pass. With P002-P004 as warnings (critical = P001, P005): 5/155 pass. With only P001 critical: 86/155 pass. So the severity assignment, not the specs' quality alone, determines whether the gate is informative.
- Lenient score: no spec reaches 6/6 under either scoring; lenient mean 0.375 vs strict 0.119.

### Manual validation sheet
`manual-validation-sheet.csv`: 40 failed check findings, random (seed 20261210) stratified by principle (7/7/7/7/6/6), labels PROVISIONAL, `rater1`/`rater2` empty; agreement not computed.

## Caveats
- 30/185 specs (16%) produced no result: 11 stack overflows, 8 resource-limit kills (4 re-tried at 5 GB cap, killed), 11 loader rejections (mostly 3.1 `type` arrays). This is itself a finding about the tool on large or recursive specs, but also means rates are for the survivors. The brief's per-spec cap of 2500 MB was not applied (the warning arrived after the runs); the 6 GB `ulimit -v` limit may itself have caused Go "out of memory" aborts, which is why 8 were retried.
- Pass-rate numbers for P002, P003, P008 sit at the floor, so stratum differences there are uninformative.
- Per-check denominators vary because the tool lists only some checks per report.
- Origin heuristic is crude; "native-3.x" includes both hand-written and code-generated specs. Size tercile bounds use all 185 specs including failed ones.
- Tool messages for many findings are generic, so the sheet's excerpts are weak.
- The old sample size is 50, not 70 as in the brief.

## Provisional items
All 40 labels in `manual-validation-sheet.csv` (18 genuine problem, 15 legitimate alternative practice, 7 undecided). They were assigned from check semantics and the tool message only; the specs were NOT inspected, so treat them as placeholders for human raters, not as evidence on checker false-positive rate.

## Files
README.md, analysis.json, manual-validation-sheet.csv, sample.csv, sample-meta.json, list.json, specs/, reports/ (per-spec `validation-report-latest.json`, stderr/stdout, `exit-codes.txt`, `retry-noulimit/`), tools: `~/development/driveby/tools/revision/corpus/{sample_corpus.py,run_strict.sh,run_strict_resume.sh,analyse_corpus.py}`.
