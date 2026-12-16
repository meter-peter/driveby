#!/usr/bin/env python3 -I
"""Wall-clock latency of the composed Spectral+Vacuum gate run as one CI step (sequential, incl.
process start-up and verdict combination), and of the DriveBy v3.3.0 strict gate, on the 25 static inputs.
3 runs per input; runs alternate between gates. With any argument, also times Spectral and Vacuum alone
and writes composed-gate-latency-all.json (one consistent session for Table 9). Co-author review 2026-12-16 (R2 comment 7)."""
import json, subprocess, time, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path("/home/meter-peter/development/driveby")
OUT = ROOT / "results/revision-2026-12/static-baseline"
INJ = ROOT / "results/per-check-injection"
GATE = Path(__file__).parent / "composed_gate.sh"
SP = OUT / "tools/node_modules/.bin/spectral"
VA = OUT / "tools/node_modules/@quobix/vacuum/bin/vacuum"
DB = ROOT / "driveby-cli/driveby-v2"
CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=2500M", "-p", "MemorySwapMax=0", "timeout", "180"]
names = ["_baseline"] + sorted(p.name for p in INJ.iterdir() if p.is_dir() and p.name != "_baseline" and (p / "openapi.json").exists())
inputs = [(n, INJ / n / "openapi.json") for n in names] + [("suite-" + a, ROOT / "apis" / a / "openapi.json") for a in ("bad-docs-api", "no-auth-api", "broken-api", "slow-api", "perfect-api")]
def t(cmd):
    s = time.perf_counter(); p = subprocess.run(CAP + cmd, capture_output=True, text=True); return (time.perf_counter() - s) * 1000, p.returncode
res = []
for name, spec in inputs:
    c, d, sp, va = [], [], [], []
    for _ in range(3):
        ms, rc_c = t([str(GATE), str(spec)]); c.append(ms)
        ms, rc_d = t([str(DB), "validate-only", "--openapi", str(spec), "--host", "localhost", "--validation-mode", "strict", "--report-dir", "/tmp/claude-1000/s/284928899749/scratchpad/dbrep"]); d.append(ms)
        ms, _ = t([str(SP), "lint", "-q", "-r", str(OUT / "spectral-oas.yaml"), "-f", "json", str(spec)]); sp.append(ms)
        ms, _ = t([str(VA), "spectral-report", "-o", "-q", str(spec)]); va.append(ms)
    res.append(dict(input=name, composed_ms=round(st.median(c), 1), composed_exit=rc_c, driveby_ms=round(st.median(d), 1), driveby_exit=rc_d,
                    spectral_ms=round(st.median(sp), 1), vacuum_ms=round(st.median(va), 1)))
    print(res[-1], flush=True)
summ = dict(n_inputs=len(res), composed_median_ms=st.median(r["composed_ms"] for r in res), driveby_median_ms=st.median(r["driveby_ms"] for r in res),
            spectral_median_ms=st.median(r["spectral_ms"] for r in res), vacuum_median_ms=st.median(r["vacuum_ms"] for r in res),
            composed_range_ms=[min(r["composed_ms"] for r in res), max(r["composed_ms"] for r in res)],
            composed_verdicts={k: sum(r["composed_exit"] == k for r in res) for k in (0, 1, 2)})
json.dump(dict(summary=summ, per_input=res), open(OUT / ("composed-gate-latency-all.json" if len(sys.argv) > 1 else "composed-gate-latency.json"), "w"), indent=1)
print(json.dumps(summ))
