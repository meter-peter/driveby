#!/usr/bin/env python3
"""Adds apis/perfect-api (5th suite spec, omitted from run_static.INPUTS) to task1-results.json."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_static as R
name, spec = "suite-perfect-api", R.ROOT / "apis/perfect-api/openapi.json"
d = R.RAW / name; d.mkdir(parents=True, exist_ok=True)
res = json.load(open(R.OUT / "task1-results.json"))
r = {"kind": "suite", "spec": str(spec.relative_to(R.ROOT))}
sp, sp_rc, sp_err = R.run_spectral(spec); va, va_rc, va_err = R.run_vacuum(spec); vh, vh_rc, vh_err = R.run_vacuum(spec, hard=True)
db, db_rc, db_err = R.run_driveby(spec, d / "driveby")
for t, x in [("spectral", sp), ("vacuum", va), ("vacuum_hard", vh)]: (d / f"{t}.json").write_text(json.dumps(x, indent=1))
r["spectral"] = {"ok": sp is not None, "exit": sp_rc, "err": sp_err, **(R.summarise_lint(sp) if sp is not None else {})}
r["vacuum"] = {"ok": va is not None, "exit": va_rc, "err": va_err, **(R.summarise_lint(va) if va is not None else {})}
r["vacuum_hard"] = {"ok": vh is not None, "exit": vh_rc, "err": vh_err, **(R.summarise_lint(vh) if vh is not None else {})}
r["driveby"] = {"ok": db is not None, "exit": db_rc, "err": db_err, **(R.summarise_db(db) if db is not None else {})}
r["latency_ms"] = {"spectral": R.time_cmd(lambda: R.run_spectral(spec)), "vacuum": R.time_cmd(lambda: R.run_vacuum(spec)),
                   "vacuum_hard": R.time_cmd(lambda: R.run_vacuum(spec, True)), "driveby": R.time_cmd(lambda: R.run_driveby(spec, d / "driveby"))}
res[name] = r
(R.OUT / "task1-results.json").write_text(json.dumps(res, indent=1))
print(r["driveby"].get("passed"), r["spectral"].get("by_severity"), r["vacuum"].get("by_severity"))
