#!/usr/bin/env python3
"""Task 2: run DriveBy strict, Spectral, Vacuum on old/new of each pair; compute deltas, change-attribution and proposed labels (PROVISIONAL)."""
import json, sys, csv, yaml, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_static as R
W = R.OUT / "task2-work"
pairs = json.load(open(W / "pairs.json"))

class L(yaml.SafeLoader): pass
L.add_constructor('tag:yaml.org,2002:value', lambda l, n: l.construct_scalar(n))
def tojson(src, dst):
    d = yaml.load(open(src), Loader=L); Path(dst).write_text(json.dumps(d, default=str)); return d
def changed_paths(a, b, p=()):
    out = set()
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b: out.add(p + (k,))
            else: out |= changed_paths(a[k], b[k], p + (k,))
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            if i >= len(a) or i >= len(b): out.add(p + (i,))
            else: out |= changed_paths(a[i], b[i], p + (i,))
    elif a != b: out.add(p)
    return out
def related(fp, cps):
    fp = tuple(fp)
    return any(cp[:len(fp)] == fp or fp[:len(cp)] == cp for cp in cps)
def keyset(findings, errs_only=False):
    return {(f["code"], tuple(f.get("path") or ()), f["severity"]) for f in findings if (not errs_only or f["severity"] == 0)}
KW = {"P001": None, "P002": ("description", "summary", "example", "contact", "license", "title"), "P003": ("responses", "4", "5", "default"),
      "P004": ("schema", "type", "format", "minimum", "maximum", "maxLength", "minLength", "pattern", "enum", "properties"),
      "P005": ("security", "securitySchemes"), "P008": ("version", "info", "description")}
rows, allres = [], {}
for pr in pairs:
    d = W / "pairs" / pr["id"]; r = {"meta": pr}
    docs = {}
    for side in ("old", "new"):
        docs[side] = tojson(d / f"{side}.yaml", d / f"{side}.json")
        sp, *_ = R.run_spectral(d / f"{side}.yaml"); va, *_ = R.run_vacuum(d / f"{side}.yaml")
        db, _, dberr = R.run_driveby(d / f"{side}.json", d / f"db-{side}")
        rep = subprocess.run(R.CAP + [str(R.VACUUM), "report", "-o", "-q", str(d / f"{side}.yaml")], capture_output=True, text=True)
        try: score = json.loads(rep.stdout[rep.stdout.find("{"):])["statistics"]["overallScore"]
        except Exception: score = None
        r[side] = {"spectral": sp, "vacuum": va, "vacuum_score": score, "driveby": R.summarise_db(db) if db else None, "driveby_err": dberr}
    cps = changed_paths(docs["old"], docs["new"]); r["n_changed_paths"] = len(cps)
    r["changed_paths_sample"] = ["/".join(map(str, c)) for c in sorted(cps, key=str)[:8]]
    o, n = r["old"], r["new"]
    row = {"pair_id": pr["id"], "provider": pr["provider"], "path": pr["path"], "old_commit": pr["old_commit"][:10], "new_commit": pr["new_commit"][:10],
           "old_date": pr["old_date"], "new_date": pr["new_date"], "n_changed_spec_paths": len(cps)}
    # DriveBy
    if o["driveby"] and n["driveby"]:
        row["driveby_old"] = f'{o["driveby"]["passed"]}/{o["driveby"]["total"]}'; row["driveby_new"] = f'{n["driveby"]["passed"]}/{n["driveby"]["total"]}'
        newfail = sorted(p for p in n["driveby"]["principles"] if o["driveby"]["principles"].get(p) and not n["driveby"]["principles"][p])
        fixed = sorted(p for p in n["driveby"]["principles"] if not o["driveby"]["principles"].get(p, True) and n["driveby"]["principles"][p])
        newchecks = sum(len(set(v) - set(o["driveby"]["failed_checks"].get(p, []))) for p, v in n["driveby"]["failed_checks"].items())
        row["driveby_new_failed_principles"] = ";".join(newfail); row["driveby_fixed_principles"] = ";".join(fixed); row["driveby_new_failed_checks"] = newchecks
        row["driveby_flag"] = "regression" if (newfail or newchecks) else ("change-improve" if fixed else "none")
        attrib = []
        for p in newfail:
            kws = KW.get(p)
            attrib.append(kws is None or any(any(str(k).startswith(kw) or kw in str(k) for k in cp for kw in kws) for cp in cps))
        row["driveby_attributable"] = "" if not newfail else ("yes" if all(attrib) else "no")
    else:
        row["driveby_old"] = row["driveby_new"] = "n/a"; row["driveby_flag"] = "tool-failure"; row["driveby_attributable"] = ""
        row["driveby_note"] = (o["driveby_err"] or n["driveby_err"] or "")[:80]
    # lint tools
    for tool in ("spectral", "vacuum"):
        if o[tool] is None or n[tool] is None: row[f"{tool}_flag"] = "tool-failure"; continue
        ko, kn = keyset(o[tool]), keyset(n[tool])
        newf = kn - ko; newerr = {k for k in newf if k[2] == 0}
        row[f"{tool}_n_old"], row[f"{tool}_n_new"] = len(o[tool]), len(n[tool])
        row[f"{tool}_new_findings"] = len(newf); row[f"{tool}_new_errors"] = len(newerr)
        row[f"{tool}_flag"] = "regression" if newerr else "none"
        att = [k for k in newerr if related(k[1], cps)]
        row[f"{tool}_new_errors_in_changed_region"] = len(att)
        row[f"{tool}_new_error_rules"] = ";".join(sorted({k[0] for k in newerr}))
        row[f"{tool}_attributable"] = "" if not newerr else ("yes" if att else "no")
    row["vacuum_score_old"], row["vacuum_score_new"] = o["vacuum_score"], n["vacuum_score"]
    row["vacuum_score_delta"] = (n["vacuum_score"] - o["vacuum_score"]) if None not in (o["vacuum_score"], n["vacuum_score"]) else ""
    row["composed_flag"] = "regression" if "regression" in (row.get("spectral_flag"), row.get("vacuum_flag")) else "none"
    # PROVISIONAL proposed label (rule-based, justification in text)
    flags = [t for t in ("driveby", "spectral", "vacuum") if row.get(f"{t}_flag") == "regression"]
    if not flags: lab, why = "no-flag", "no tool reports a new error/failed principle between versions"
    else:
        atts = [row.get(f"{t}_attributable") for t in flags]
        if "yes" in atts: lab, why = "plausible-true-regression", f"{'/'.join(flags)} flag(s); new finding lies in region changed by the commit (path-overlap heuristic)"
        else: lab, why = "plausible-false-alarm", f"{'/'.join(flags)} flag(s) but new finding not in changed region (likely artifact/shifted ref); needs human check"
    row["proposed_label"] = lab + " [PROVISIONAL]"; row["proposed_justification"] = why
    row["human_label"] = ""; row["human_note"] = ""
    rows.append(row); allres[pr["id"]] = r
    print(pr["id"], row["driveby_old"], row["driveby_new"], row.get("spectral_new_errors"), row.get("vacuum_new_errors"), row["vacuum_score_delta"], lab, file=sys.stderr)
(R.OUT / "task2-results.json").write_text(json.dumps(allres, indent=1, default=str))
cols = list(dict.fromkeys(k for r in rows for k in r))
with open(R.OUT / "task2-labelling.csv", "w", newline="") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
