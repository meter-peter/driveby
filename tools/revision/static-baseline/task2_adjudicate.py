#!/usr/bin/env python3
"""Evidence sheet for the authors' adjudication of flagged real-change pairs (co-author review 2026-12-16, R1.C10).
Re-runs DriveBy v3.3.0 (driveby-v2) on old/new of each of the 30 pairs (memory-capped), reuses the stored
Spectral/Vacuum results of task2-results.json, and writes task2-adjudication/{evidence.json, sheet.md, labels.csv}.
Labels are left empty for the authors; nothing here is a label."""
import json, sys, subprocess, difflib, csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_static as R
W = R.OUT / "task2-work"; O = R.OUT / "task2-adjudication"; O.mkdir(exist_ok=True)
DB = R.ROOT / "driveby-cli/driveby-v2"
res = json.load(open(R.OUT / "task2-results.json"))
def run_db(spec, rd):
    rd.mkdir(parents=True, exist_ok=True)
    for f in rd.glob("validation-report-*"): f.unlink()
    p = subprocess.run(R.CAP + [str(DB), "validate-only", "--openapi", str(spec), "--host", "localhost", "--protocol", "https", "--port", "443",
                                "--validation-mode", "strict", "--report-dir", str(rd)], capture_output=True, text=True)
    f = rd / "validation-report-latest.json"
    return (json.loads(f.read_text()), p.returncode) if f.exists() else (None, p.returncode)
def checks(rep):
    out = {}
    for q in rep["principles"]:
        msgs = (q.get("Details") or {}).get("messages") or []
        for k, v in ((q.get("Details") or {}).get("checks") or {}).items():
            out[(q["Principle"]["id"], k)] = (v, [m for m in msgs if isinstance(m, str)][:6])
    return out
def errs(findings):
    return {(f["code"], "/".join(map(str, f.get("path") or ()))): f.get("message", "") for f in (findings or []) if f.get("severity") == 0}
ev = {}
for pid in sorted(res):
    d = W / "pairs" / pid; r = res[pid]; e = {"meta": r["meta"], "n_changed_paths": r["n_changed_paths"]}
    o, oc = run_db(d / "old.json", d / "db3-old"); n, nc = run_db(d / "new.json", d / "db3-new")
    e["driveby_v330"] = {"old_exit": oc, "new_exit": nc, "ok": bool(o and n)}
    if o and n:
        co, cn = checks(o), checks(n)
        e["driveby_v330"]["passed_old"] = sum(q["Passed"] for q in o["principles"]); e["driveby_v330"]["passed_new"] = sum(q["Passed"] for q in n["principles"])
        e["driveby_v330"]["new_failed_checks"] = [{"check": f"{k[0]}: {k[1]}", "messages_new": cn[k][1]} for k in sorted(cn) if not cn[k][0] and co.get(k, (True,))[0]]
        e["driveby_v330"]["fixed_checks"] = [f"{k[0]}: {k[1]}" for k in sorted(cn) if cn[k][0] and not co.get(k, (True,))[0]]
    for tool in ("spectral", "vacuum"):
        a, b = errs(r["old"][tool]), errs(r["new"][tool])
        e[tool + "_new_errors"] = [{"rule": k[0], "path": k[1], "message": b[k]} for k in sorted(set(b) - set(a))]
    e["vacuum_score"] = [r["old"]["vacuum_score"], r["new"]["vacuum_score"]]
    e["flagged_by"] = [t for t, x in (("DriveBy v3.3.0", e["driveby_v330"].get("new_failed_checks")), ("Spectral", e["spectral_new_errors"]), ("Vacuum", e["vacuum_new_errors"])) if x]
    if e["flagged_by"]:
        old = (d / "old.yaml").read_text().splitlines(); new = (d / "new.yaml").read_text().splitlines()
        diff = list(difflib.unified_diff(old, new, "old.yaml", "new.yaml", n=1, lineterm=""))
        e["diff_stats"] = {"added": sum(l.startswith("+") and not l.startswith("+++") for l in diff), "removed": sum(l.startswith("-") and not l.startswith("---") for l in diff)}
        (O / f"{pid}.diff").write_text("\n".join(diff) + "\n")
        e["changed_paths_sample"] = r.get("changed_paths_sample")
    ev[pid] = e; print(pid, e["flagged_by"], e["driveby_v330"].get("passed_old"), e["driveby_v330"].get("passed_new"), flush=True)
json.dump(ev, open(O / "evidence.json", "w"), indent=1)
flag = [p for p in ev if ev[p]["flagged_by"]]
with open(O / "labels.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["pair_id", "provider", "flagged_by", "finding", "proposed_label_PROVISIONAL", "justification", "author_label", "author_note"])
    for p in flag:
        for x in ev[p]["driveby_v330"].get("new_failed_checks", []): w.writerow([p, ev[p]["meta"]["provider"], "DriveBy", x["check"], "", "", "", ""])
        for t in ("spectral", "vacuum"):
            for x in ev[p][t + "_new_errors"]: w.writerow([p, ev[p]["meta"]["provider"], t, f'{x["rule"]} at {x["path"]}', "", "", "", ""])
print("flagged:", flag, "DriveBy no report:", [p for p in ev if not ev[p]["driveby_v330"]["ok"]])
