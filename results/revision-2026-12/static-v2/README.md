# 20261210-mdpi-rev-static-v2: static validation, old vs fixed DriveBy
Brief: registered in tracking/RUNS.md (no separate brief; follow-up of runs static-baseline and corpus).    Status: done

## Question(s)
Do the determinism/conformance fixes (DriveBy branch fix/revision-determinism-conformance, commits 592b411 and 10ad970) change any static verdict reported in the paper or in the revision runs? Are reports now repeatable? (R1.2, R2.4, R1.5)

## Setup
- Old binary: driveby-cli/driveby (d8bfa65). New: driveby-cli/driveby-v2 (592b411 for the controlled/suite/feedback/corpus runs; rebuilt at 10ad970 for repeat/ and the 40x P005 check).
- Every run: `systemd-run --user --scope -p MemoryMax=2500M -p MemorySwapMax=0 timeout 120 <bin> validate-only --validation-mode strict ...`, sequential.
- Inputs: results/per-check-injection/* (baseline, 15 mutations, 4 combinations), apis/{bad-docs,no-auth,broken,slow,perfect}-api, results/sdt-feedback/petstore-{baseline,revised}, corpus sample (185, revision-2026-12/corpus/sample.csv).

## Commands
tools/revision/static-v2/run.sh; tools/revision/static-v2/analyse.py; tools/revision/static-v2/repeat.sh

## Results
- Controlled, suite and Petstore inputs: principle verdicts identical between old and new binary on every input (controlled-comparison.txt). Paper results for the controlled arm, the suite and Table tab:eval-feedback stand.
- Report repeatability on these inputs (3 runs each): old binary produced 2-3 distinct reports on 11 of 24 inputs with a report (ordering of messages/lists; P003 check values); new binary at 592b411 produced 1 distinct report on 23 of 24 inputs (_combo_triple_80445: summary tag order). After 10ad970: 10 runs per input give 1 distinct report on all 22 inputs; p005-strip-security-schemes checked with 40 runs: 1 distinct report (the old binary at 592b411 gave 2 distinct in 40 runs).
- Corpus (new binary, 184 of 185 specs run; run stopped at the last spec): the same 155 specs produce reports; per-principle pass counts identical to the old binary (P001 86, P002 1, P003 0, P004 8, P005 16, P008 0); no principle verdict changed on any spec. Exit codes: 165 x 1 (report, gate failed), 13 x 137 (memory cap 2.5 GB), 6 x 2.
- pair17 (APIs.guru tvmaze, static-baseline task 2): old binary 20 runs on one document: 4xx check true 14 / false 6; new binary 20 runs: identical reports, check false (correct: some operations lack 4xx responses).

- Repeatability on public specifications (repeat/: first 30 corpus specs < 400 kB that validated, 10 runs each, both binaries): old binary: 30/30 specs give non-identical reports across runs (ordering), 9/30 differ at check level (pass/fail of at least one check), 0/30 differ in any principle verdict. New binary (10ad970): 0/30 non-identical reports.

## Caveats
- Verdict-level non-determinism in the old binary was confined to P003 per-operation checks; it did not flip any principle verdict in these inputs because other P003 checks failed as well, but it could have.
- The scopes killed at the memory cap produce desktop "Memory Shortage Avoided" notifications; available system memory stayed ≥ 20 GB.

## Provisional items
None.

## Files
controlled/, suite/, feedback/, corpus/, controlled-comparison.txt, repeat/ (when done)
