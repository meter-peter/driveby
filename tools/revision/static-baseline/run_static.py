#!/usr/bin/env python3
"""Task 1: static head-to-head. DriveBy strict vs Spectral(spectral:oas) vs Vacuum(default)
(+ Vacuum hard-mode as supplementary upper bound) on the SDT check-level mutation suite.
Reads existing mutated specs (read-only) from results/per-check-injection and apis/.
Writes raw JSON + results.json into results/revision-2026-12/static-baseline/.
"""
import json, subprocess, time, statistics, collections, sys, os, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/revision-2026-12/static-baseline"
RAW = OUT / "raw/task1"
TOOLS = OUT / "tools/node_modules"
SPECTRAL = TOOLS / ".bin/spectral"
VACUUM = TOOLS / "@quobix/vacuum/bin/vacuum"
DRIVEBY = ROOT / "driveby-cli/driveby"
RULESET = OUT / "spectral-oas.yaml"
INJ = ROOT / "results/per-check-injection"
N_RUNS = 3

CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=2500M", "-p", "MemorySwapMax=0", "timeout", "180"]
SEV = {0: "error", 1: "warn", 2: "info", 3: "hint"}

# ---- inputs -------------------------------------------------------------
INPUTS = [("baseline", "control", INJ / "_baseline/openapi.json")]
SINGLE = ["p001-duplicate-opid", "p001-invalid-method", "p002-strip-descriptions", "p002-strip-examples",
          "p002-strip-contact", "p003-strip-4xx-5xx", "p003-strip-shared-responses",
          "p004-untype-request-bodies", "p004-strip-constraints", "p005-strip-security-schemes",
          "p005-strip-global-security", "p005-strip-op-security", "p008-invalid-version",
          "p008-strip-strategy-doc", "p009-strip-param-examples"]
for m in SINGLE:
    INPUTS.append((m, "single", INJ / m / "openapi.json"))
# combos (dir -> mutations, identified from summary.json + DriveBy reports)
COMBOS = {"_combo_pair_43809": ["p001-invalid-method", "p002-strip-examples"],
          "_combo_pair_62087": ["p001-duplicate-opid", "p003-strip-4xx-5xx"],
          "_combo_triple_80445": ["p002-strip-descriptions", "p003-strip-4xx-5xx", "p005-strip-security-schemes"],
          "_combo_pair_86608": ["p004-strip-constraints", "p008-invalid-version"]}  # unevaluable (parser panic)
for d in COMBOS:
    INPUTS.append((d, "combo", INJ / d / "openapi.json"))
for a in ["bad-docs-api", "no-auth-api", "broken-api", "slow-api"]:
    INPUTS.append(("suite-" + a, "suite", ROOT / "apis" / a / "openapi.json"))

# ---- mapping injected defect -> rules that should fire (CONSERVATIVE) -----
# Only rules whose documented intent matches the injected defect. Rules are listed
# per tool family; a mutation is "detected" iff the count of findings of >=1 listed rule
# strictly increases w.r.t. the baseline run of the same tool. Empty list = the tool
# family has no rule with that intent in ANY of its rulesets (so non-detection is by construction).
SP_OAS = "spectral"
MAP = {
 "p001-duplicate-opid":        {"any": ["operation-operationId-unique"]},
 "p001-invalid-method":        {"any": ["oas3-schema", "oas3-schema-check"]},
 "p002-strip-descriptions":    {"any": ["operation-description", "component-description", "operation-summary", "info-description"]},
 "p002-strip-examples":        {"any": ["oas3-missing-example"]},
 "p002-strip-contact":         {"any": ["info-contact", "info-license"]},
 "p003-strip-4xx-5xx":         {"any": ["operation-4xx-response", "owasp-define-error-responses-401", "owasp-define-error-responses-500", "owasp-define-error-validation"]},
 "p003-strip-shared-responses": {"any": []},
 "p004-untype-request-bodies": {"any": ["oas-missing-type"]},
 "p004-strip-constraints":     {"any": ["owasp-string-restricted", "owasp-integer-limit", "owasp-integer-format"]},
 "p005-strip-security-schemes": {"any": ["oas3-operation-security-defined"]},
 "p005-strip-global-security": {"any": []},
 "p005-strip-op-security":     {"any": []},   # no real defect (global security intact)
 "p008-invalid-version":       {"any": []},
 "p008-strip-strategy-doc":    {"any": []},
 "p009-strip-param-examples":  {"any": ["oas3-missing-example"]},
}
# DriveBy expectation (principle) follows the paper's definition.
DB_TARGET = {m: m.split("-")[0].upper() for m in SINGLE}
NO_REAL_DEFECT = {"p005-strip-op-security"}


def expected_rules(name):
    if name in MAP:
        return MAP[name]["any"]
    if name in COMBOS:
        r = []
        for m in COMBOS[name]:
            r += MAP[m]["any"]
        return r
    if name.startswith("suite-"):
        return None
    return []


# ---- runners --------------------------------------------------------------
def parse_json_tail(txt):
    i = txt.find("[")
    return json.loads(txt[i:]) if i >= 0 else None


def run_spectral(spec):
    p = subprocess.run(CAP + [str(SPECTRAL), "lint", "-r", str(RULESET), "-f", "json", str(spec)],
                       capture_output=True, text=True)
    try:
        return parse_json_tail(p.stdout), p.returncode, p.stderr[-300:]
    except Exception as e:
        return None, p.returncode, f"parse: {e}; {p.stderr[-300:]}"


def run_vacuum(spec, hard=False):
    cmd = CAP + [str(VACUUM), "spectral-report", "-o", "-q"] + (["-z"] if hard else []) + [str(spec)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return parse_json_tail(p.stdout), p.returncode, p.stderr[-300:]
    except Exception as e:
        return None, p.returncode, f"parse: {e}; {p.stderr[-300:]}"


def run_driveby(spec, repdir):
    repdir.mkdir(parents=True, exist_ok=True)
    for f in repdir.glob("validation-report-*"):
        f.unlink()
    cmd = CAP + [str(DRIVEBY), "validate-only", "--openapi", str(spec), "--host", "localhost", "--protocol", "https",
           "--port", "443", "--validation-mode", "strict", "--report-dir", str(repdir)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    lat = repdir / "validation-report-latest.json"
    if not lat.exists():
        return None, p.returncode, (p.stderr or p.stdout)[:200].replace("\n", " ")
    return json.loads(lat.read_text()), p.returncode, ""


def time_cmd(fn, n=N_RUNS):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(ts), 1), [round(x, 1) for x in ts]


def summarise_lint(findings):
    c = collections.Counter(f["code"] for f in findings)
    sev = collections.Counter(SEV.get(f["severity"], str(f["severity"])) for f in findings)
    by_rule_sev = collections.defaultdict(lambda: collections.Counter())
    for f in findings:
        by_rule_sev[f["code"]][SEV.get(f["severity"])] += 1
    return {"n": len(findings), "by_severity": dict(sev), "by_rule": dict(c),
            "rule_severity": {k: dict(v) for k, v in by_rule_sev.items()}}


def summarise_db(rep):
    pr = {}
    failed = {}
    for p in rep["principles"]:
        pid = p["Principle"]["id"]
        pr[pid] = bool(p["Passed"])
        checks = (p.get("Details") or {}).get("checks") or {}
        failed[pid] = sorted(k for k, v in checks.items() if not v)
    return {"status": rep["status"], "exit_code": rep["exit_code"], "passed": sum(pr.values()), "total": len(pr),
            "principles": pr, "failed_checks": failed,
            "severity_of_failed": {pid: next(p["Principle"]["severity"] for p in rep["principles"] if p["Principle"]["id"] == pid)
                                   for pid, ok in pr.items() if not ok},
            "summary": rep.get("summary")}


def main():
    res = {}
    for name, kind, spec in INPUTS:
        d = RAW / name
        d.mkdir(parents=True, exist_ok=True)
        r = {"kind": kind, "spec": str(spec.relative_to(ROOT))}
        # one functional run each + 5 timing runs
        sp, sp_rc, sp_err = run_spectral(spec)
        va, va_rc, va_err = run_vacuum(spec)
        vh, vh_rc, vh_err = run_vacuum(spec, hard=True)
        db, db_rc, db_err = run_driveby(spec, d / "driveby")
        for tool, data in [("spectral", sp), ("vacuum", va), ("vacuum_hard", vh)]:
            (d / f"{tool}.json").write_text(json.dumps(data, indent=1))
        r["spectral"] = {"ok": sp is not None, "exit": sp_rc, "err": sp_err, **(summarise_lint(sp) if sp is not None else {})}
        r["vacuum"] = {"ok": va is not None, "exit": va_rc, "err": va_err, **(summarise_lint(va) if va is not None else {})}
        r["vacuum_hard"] = {"ok": vh is not None, "exit": vh_rc, "err": vh_err, **(summarise_lint(vh) if vh is not None else {})}
        r["driveby"] = {"ok": db is not None, "exit": db_rc, "err": db_err, **(summarise_db(db) if db is not None else {})}
        # latency
        r["latency_ms"] = {}
        r["latency_ms"]["spectral"] = time_cmd(lambda: run_spectral(spec))
        r["latency_ms"]["vacuum"] = time_cmd(lambda: run_vacuum(spec))
        r["latency_ms"]["vacuum_hard"] = time_cmd(lambda: run_vacuum(spec, hard=True))
        r["latency_ms"]["driveby"] = time_cmd(lambda: run_driveby(spec, d / "driveby"))
        res[name] = r
        print(name, r["spectral"].get("by_severity"), r["vacuum"].get("by_severity"),
              r["driveby"].get("passed"), r["latency_ms"]["driveby"][0], file=sys.stderr)
    (OUT / "task1-results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
