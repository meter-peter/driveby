# Revision experiments (MDPI Information, manuscript information-4737075, round 1)

Raw results and READMEs of the experiments run for the first revision of the SDT paper, December 2026.
Each arm has its own README (question, setup, exact commands, every number, caveats).

| Directory | Arm | Reviewer comments |
|---|---|---|
| static-baseline/ | DriveBy vs Spectral/Vacuum (controlled inputs, suite, Petstore); 30 real version pairs from APIs.guru history | R1.4, R1.5, R2.2, R2.7 |
| corpus/ | Stratified APIs.guru sample (one 3.x spec per provider, seed 20261210, 185 specs) | R1.6, R2.3 |
| static-v2/ | Static re-run, DriveBy v3.2.0 vs fixed build; repeatability (10 runs x 30 specs) | R1.2, R1.5, R2.4 |
| runtime/ | P006 vs Schemathesis, 7 fault variants, repeated runs, sweep, resource dependencies, G4 (DriveBy v3.2.0) | R1.2, R1.3, R1.4, R1.7, R2.4, R2.6 |
| runtime-v2/ | Same arms with the first fixed build (superseded; exposed two further defects) | R1.7 |
| runtime-v3/ | Same arms with the final build (results reported in the paper) | R1.2, R1.3, R1.7, R2.4, R2.6 |
| xsdlc-effort/ | XSDLC claim vs rendered configuration (`crossplane render`) | R1.8 |
| repair/ | Controlled report-driven repair (C0/C1/C2, 7 specs, Claude Code + Sonnet) and implementation consistency | R1.9, R2.5 |

- Scripts: `tools/revision/` (one directory per arm). Runtime services: `tools/revision/runtime/` (Dockerfile.base, variants/).
- DriveBy builds: v3.2.0 (d8bfa65) as submitted; fixes in 592b411, 10ad970, 26c9d8c, de9a2bb (= v3.3.0). Each README records the commit and binary sha256 it used.
- `raw-results.tar.xz` contains every raw output file of these arms (reports, logs, per-run JSON). Public specifications are not included; they are listed with URL and sha256 in `corpus/sample.csv`, `repair/selected.json` and `static-baseline/` and can be re-downloaded from APIs.guru.
- All tool invocations ran sequentially under a 2.5 GB memory cap (`systemd-run --scope -p MemoryMax=2500M`).
- Items marked PROVISIONAL in the READMEs are judgements by the authors' tooling that were not confirmed by independent raters.
