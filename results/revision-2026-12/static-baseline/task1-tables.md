### Table A: mutations and combinations (detected yes/no, mapped rules | looser: number of new findings vs. own baseline)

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

### Table B: gate verdicts (error-severity gate; DriveBy = strict exit code) and median latency of 3 runs (ms)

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

### Table C: baseline findings per tool (false positives on the defect-free control)

- spectral: 29 findings, by severity {'warn': 15, 'error': 14}; error-severity rules: oas3-schema, oas3-valid-media-example, oas3-valid-schema-example
- vacuum: 79 findings, by severity {'warn': 26, 'info': 53}; error-severity rules: 
- vacuum_hard: 142 findings, by severity {'warn': 38, 'error': 51, 'info': 53}; error-severity rules: owasp-integer-format, owasp-integer-limit, owasp-jwt-best-practices, owasp-rate-limit, owasp-string-restricted
- driveby: 6/6 principles pass, status passed