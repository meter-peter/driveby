#!/usr/bin/env python3
"""Post-process task1-results.json into detection tables (markdown). Uses MAP/COMBOS from run_static.py (fixed before the results were inspected)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_static as R
res = json.load(open(R.OUT / "task1-results.json"))
base = res["baseline"]

def cnt(r, tool, rules): return sum(r[tool]["by_rule"].get(x, 0) for x in rules)
def mapped(name, tool):
    rules = R.expected_rules(name)
    r = res[name]
    if not r[tool]["ok"]: return "n/a"
    if not rules: return "no" if name in R.MAP or name in R.COMBOS else "-"
    return "yes" if cnt(r, tool, rules) > cnt(base, tool, rules) else "no"
def loose(name, tool):
    r = res[name]
    if not r[tool]["ok"]: return "n/a"
    new = {k: v - base[tool]["by_rule"].get(k, 0) for k, v in r[tool]["by_rule"].items()}
    return str(sum(v for v in new.values() if v > 0))
def targets(name):
    if name in R.COMBOS: return [m.split("-")[0].upper() for m in R.COMBOS[name]]
    return [R.DB_TARGET[name]] if name in R.DB_TARGET else []
def db_mapped(name):
    d = res[name]["driveby"]
    if not d["ok"]: return "n/a (loader rejected)"
    t = targets(name)
    if name in R.NO_REAL_DEFECT: pass
    flipped = [p for p in t if base["driveby"]["principles"].get(p) and not d["principles"].get(p, True)]
    return "yes" if (flipped and len(flipped) == len(set(t))) else "no"
def db_loose(name):
    d = res[name]["driveby"]
    if not d["ok"]: return "n/a"
    b = base["driveby"]["failed_checks"]; n = 0
    for p, fl in d["failed_checks"].items(): n += len(set(fl) - set(b.get(p, [])))
    return str(n)
def gate_err(name, tool): 
    r = res[name][tool]; return "n/a" if not r["ok"] else r["by_severity"].get("error", 0)
def lat(name, tool): return res[name]["latency_ms"][tool][0]
L = []
L.append("### Table A: mutations and combinations (detected yes/no, mapped rules | looser: number of new findings vs. own baseline)\n")
L.append("| input | DriveBy mapped | DriveBy new failed checks | Spectral mapped | Spectral new findings | Vacuum mapped | Vacuum new findings | Composed S+V mapped | Spectral err | Vacuum err |")
L.append("|---|---|---|---|---|---|---|---|---|---|")
tally = {k: [0, 0] for k in ["db", "sp", "va", "co"]}
for name in res:
    if res[name]["kind"] not in ("single", "combo"): continue
    s, v = mapped(name, "spectral"), mapped(name, "vacuum")
    co = "yes" if "yes" in (s, v) else ("n/a" if "n/a" in (s, v) else "no")
    d = db_mapped(name)
    if name not in R.NO_REAL_DEFECT and res[name]["kind"] != "combo" or res[name]["kind"] == "combo":
        pass
    L.append(f"| {name} | {d} | {db_loose(name)} | {s} | {loose(name,'spectral')} | {v} | {loose(name,'vacuum')} | {co} | {gate_err(name,'spectral')} | {gate_err(name,'vacuum')} |")
    if res[name]["kind"] == "single" and name not in R.NO_REAL_DEFECT:
        for k, x in [("db", d), ("sp", s), ("va", v), ("co", co)]:
            tally[k][1] += 1; tally[k][0] += x == "yes"
L.append("\nSingle mutations with a real defect (14, excluding p005-strip-op-security): detected yes/total: " + "; ".join(f"{k} {a}/{b}" for k, (a, b) in tally.items()))
L.append("\n### Table B: gate verdicts (error-severity gate; DriveBy = strict exit code) and median latency of 3 runs (ms)\n")
L.append("| input | DriveBy passed/6 | DriveBy exit | Spectral err | Vacuum err | composed gate | lat DriveBy | lat Spectral | lat Vacuum | lat composed (S+V) |")
L.append("|---|---|---|---|---|---|---|---|---|---|")
for name, r in res.items():
    se, ve = gate_err(name, "spectral"), gate_err(name, "vacuum")
    gate = "FAIL" if (se if isinstance(se,int) else 0) + (ve if isinstance(ve,int) else 0) > 0 else "pass"
    d = r["driveby"]
    L.append(f"| {name} | {d.get('passed','n/a')}/{d.get('total','n/a')} | {d.get('exit','')}/{d.get('status','')} | {se} | {ve} | {gate} | {lat(name,'driveby')} | {lat(name,'spectral')} | {lat(name,'vacuum')} | {round(lat(name,'spectral')+lat(name,'vacuum'),1)} |")
import statistics
L.append("\nMedian over inputs of median latency (ms): " + ", ".join(f"{t} {statistics.median(res[n]['latency_ms'][t][0] for n in res)}" for t in ["driveby","spectral","vacuum","vacuum_hard"]))
# baseline rule listing
L.append("\n### Table C: baseline findings per tool (false positives on the defect-free control)\n")
for t in ["spectral", "vacuum", "vacuum_hard"]:
    b = base[t]; L.append(f"- {t}: {b['n']} findings, by severity {b['by_severity']}; error-severity rules: " + ", ".join(sorted(k for k, v in b["rule_severity"].items() if 'error' in v)))
L.append(f"- driveby: {base['driveby']['passed']}/{base['driveby']['total']} principles pass, status {base['driveby']['status']}")
Path(R.OUT / "task1-tables.md").write_text("\n".join(L))
print("\n".join(L))
