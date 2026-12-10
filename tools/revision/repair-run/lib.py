import json, subprocess, hashlib, shutil, collections, sys
from pathlib import Path
ROOT = Path("/home/meter-peter/development/driveby")
OUT = ROOT / "results/revision-2026-12/repair"
DB = ROOT / "driveby-cli/driveby-v2"
NM = ROOT / "results/revision-2026-12/static-baseline/tools/node_modules"
SPECTRAL = NM / ".bin/spectral"; VACUUM = NM / "@quobix/vacuum/bin/vacuum"
RULESET = ROOT / "results/revision-2026-12/static-baseline/spectral-oas.yaml"
OASDIFF = ROOT / "tools/revision/repair/bin/oasdiff"
CAP = ["systemd-run","--user","--scope","-q","-p","MemoryMax=2500M","-p","MemorySwapMax=0","timeout","180"]
SEV = {0:"error",1:"warn",2:"info",3:"hint"}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def driveby(spec, repdir):
    repdir = Path(repdir); repdir.mkdir(parents=True, exist_ok=True)
    for f in repdir.glob("validation-report-*"): f.unlink()
    p = subprocess.run(CAP+[str(DB),"validate-only","--openapi",str(spec),"--host","localhost","--protocol","https","--port","443","--validation-mode","strict","--report-dir",str(repdir)],capture_output=True,text=True)
    lat = repdir/"validation-report-latest.json"
    if not lat.exists(): return None, (p.stderr or p.stdout)[:300].replace("\n"," ")
    return json.loads(lat.read_text()), ""
def prin(rep): return {p["Principle"]["id"]: bool(p["Passed"]) for p in rep["principles"]}
def _tail(txt):
    i = txt.find("["); return json.JSONDecoder().raw_decode(txt[i:])[0] if i>=0 else None
def spectral(spec):
    p = subprocess.run(CAP+[str(SPECTRAL),"lint","-r",str(RULESET),"-f","json",str(spec)],capture_output=True,text=True)
    try: return _tail(p.stdout)
    except Exception: return None
def vacuum(spec):
    p = subprocess.run(CAP+[str(VACUUM),"report","-o","-q",str(spec)],capture_output=True,text=True)
    try:
        rep = json.loads(p.stdout[p.stdout.find("{"):]); st = rep["statistics"]
        return {"overall": st["overallScore"], "cats": {c["categoryName"]: c["score"] for c in st["categoryStatistics"]}}
    except Exception: return None
def lint_sum(f):
    if f is None: return None
    sev = collections.Counter(SEV.get(x["severity"]) for x in f)
    rules = collections.Counter((x["code"], SEV.get(x["severity"])) for x in f)
    return {"error": sev["error"], "warn": sev["warn"], "info": sev["info"], "n": len(f), "valid_media_example_err": sum(1 for x in f if x["code"]=="oas3-valid-media-example"), "by_rule": {f"{k[0]}|{k[1]}": v for k,v in sorted(rules.items())}}
def oasdiff(a, b):
    p = subprocess.run(CAP+[str(OASDIFF),"breaking",str(a),str(b),"-f","json"],capture_output=True,text=True)
    try: return json.loads(p.stdout or "[]") if p.stdout.strip() else [], p.stderr[-200:]
    except Exception: return None, (p.stdout+p.stderr)[-300:]
def measure(spec, tag):
    d = OUT/"raw"/tag; d.mkdir(parents=True, exist_ok=True)
    rep, err = driveby(spec, d/"driveby")
    sp = spectral(spec); va = vacuum(spec)
    if sp is not None: (d/"spectral.json").write_text(json.dumps(sp))
    return {"driveby": prin(rep) if rep else None, "driveby_err": err, "driveby_summary": rep.get("summary") if rep else None,
            "spectral": lint_sum(sp), "vacuum": va}
