#!/usr/bin/env python3
"""Task 1b: Spectral + Vacuum (+quality score) on Petstore v3 before/after the agent revision (paper tab:eval-feedback)."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_static as R
OUT = R.OUT / "raw/petstore"; OUT.mkdir(parents=True, exist_ok=True)
res = {}
for name in ["petstore-baseline", "petstore-revised"]:
    spec = R.ROOT / "results/sdt-feedback" / name / "openapi.json"
    sp, *_ = R.run_spectral(spec); va, *_ = R.run_vacuum(spec); vh, *_ = R.run_vacuum(spec, hard=True)
    p = subprocess.run([str(R.VACUUM), "report", "-o", "-q", str(spec)], capture_output=True, text=True)
    rep = json.loads(p.stdout[p.stdout.find("{"):])
    st = rep["statistics"]
    (OUT / f"{name}-spectral.json").write_text(json.dumps(sp, indent=1))
    (OUT / f"{name}-vacuum.json").write_text(json.dumps(va, indent=1))
    (OUT / f"{name}-vacuum-report-stats.json").write_text(json.dumps(st, indent=1))
    res[name] = {"spectral": R.summarise_lint(sp), "vacuum": R.summarise_lint(va), "vacuum_hard": R.summarise_lint(vh),
                 "vacuum_overall_score": st["overallScore"],
                 "vacuum_category_scores": {c["categoryName"]: c["score"] for c in st["categoryStatistics"]}}
(R.OUT / "petstore-results.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: {"sp": v["spectral"]["by_severity"], "va": v["vacuum"]["by_severity"], "score": v["vacuum_overall_score"]} for k, v in res.items()}, indent=1))
