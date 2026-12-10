import json, os, subprocess, tempfile, time, shutil
ROOT = "/home/meter-peter/development/driveby"
DRIVEBY = f"{ROOT}/driveby-cli/driveby-v2"
RT = f"{ROOT}/tools/revision/runtime"
OUT = f"{ROOT}/results/revision-2026-12/runtime-v3"
SPEC = f"{ROOT}/apis/perfect-api/openapi.json"

def svc(action, name, port=None, d=None, module="perfect-api", delay=0):
    if action == "start":
        subprocess.run([f"{RT}/svc.sh", "start", name, str(port), d, module, str(delay)], check=True)
    else:
        subprocess.run([f"{RT}/svc.sh", "stop", name])

def p006(port, spec=SPEC, auth=True, keep=None, extra=()):
    rd = tempfile.mkdtemp(dir="/tmp/rt")
    cmd = [DRIVEBY, "function-only", "--openapi", spec, "--host", "127.0.0.1", "--port", str(port),
           "--report-dir", rd, "--log-level", "error", *extra]
    if auth: cmd += ["--auth-api-key", "k"]
    t = time.time(); r = subprocess.run(cmd, capture_output=True, text=True); wall = time.time() - t
    rep = None
    for line in r.stdout.splitlines():
        if line.startswith('{"status"'):
            rep = json.loads(line); raw = line
    res = {"exit": r.returncode, "wall_s": round(wall, 3), "cmd": " ".join(cmd)}
    if rep:
        res["status"] = rep["status"]
        res["passed"] = rep["principles"][0]["Passed"]
        res["message"] = rep["principles"][0]["Message"]
        d = rep["principles"][0]["Details"]
        if isinstance(d, dict): d = d["all_results"]
        res["ops"] = {f'{e["method"]} {e["path"]}': {"status": e["status"], "code": e.get("status_code"), "errors": e.get("errors", [])} for e in d}
        if keep:
            open(keep, "w").write(raw + "\n")
    else:
        res["stderr"] = (r.stdout + r.stderr)[-500:]
    shutil.rmtree(rd, ignore_errors=True)
    return res

def p007(port, users=10, dur="15s", p95="200ms", minsucc=0.99, spec=SPEC, raw=None):
    rd = tempfile.mkdtemp(dir="/tmp/rt")
    cmd = [DRIVEBY, "load-only", "--openapi", spec, "--host", "127.0.0.1", "--port", str(port), "--auth-api-key", "k",
           "--concurrent-users", str(users), "--test-duration", dur, "--max-latency-p95", p95, "--min-success-rate", str(minsucc),
           "--report-dir", rd, "--log-level", "error"]
    t = time.time(); r = subprocess.run(cmd, capture_output=True, text=True); wall = time.time() - t
    res = {"exit": r.returncode, "wall_s": round(wall, 2), "cmd": " ".join(cmd)}
    for line in r.stdout.splitlines():
        if line.startswith('{"status"'):
            d = json.loads(line); p = d["principles"][0]; m = p["Details"]
            res.update(passed=p["Passed"], message=p["Message"], total=m["total_requests"], errors=m["error_count"],
                       p50_ms=m["latency_p50"] / 1e6, p95_ms=m["latency_p95"] / 1e6, p99_ms=m["latency_p99"] / 1e6,
                       success=1 - m["error_count"] / m["total_requests"], rps=m["requests_per_sec"])
            if raw: open(raw, "a").write(line + "\n")
    if "passed" not in res: res["stderr"] = (r.stdout + r.stderr)[-400:]
    shutil.rmtree(rd, ignore_errors=True)
    return res
