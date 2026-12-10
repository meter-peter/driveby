import json, glob, subprocess, time, shutil, os
ROOT = "/home/meter-peter/development/driveby"
ST = f"{ROOT}/tools/revision/runtime/.venv/bin/schemathesis"
def schemathesis(port, spec, rawdir, seed=42, max_examples=25, auth=True, timeout=300):
    shutil.rmtree(rawdir, ignore_errors=True); os.makedirs(rawdir)
    cmd = [ST, "run", spec, "--url", f"http://127.0.0.1:{port}", "--seed", str(seed), "--max-examples", str(max_examples),
           "--generation-deterministic", "--workers", "1", "--report", "json", "--report-dir", rawdir]
    if auth: cmd += ["-H", "X-API-Key: k"]
    t = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout); wall = time.time() - t
    open(f"{rawdir}/stdout.txt", "w").write(r.stdout + r.stderr)
    f = glob.glob(f"{rawdir}/json-*.json")
    res = {"exit": r.returncode, "wall_s": round(wall, 2), "cmd": " ".join(cmd)}
    if f:
        d = json.load(open(f[0]))
        res["test_cases"] = d["test_cases"]["generated"]
        res["failures"] = sorted({(x["code"], op) for x in d["failures"] for op in x["operations"]} if all(isinstance(o, str) for x in d["failures"] for o in x["operations"]) else set())
        res["failure_raw"] = d["failures"]
        res["errors"] = d["errors"]
    return res
