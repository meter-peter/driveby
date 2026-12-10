import sys, json; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime-v3")
from lib_v2 import *
O = f"{OUT}/task3"; os.makedirs(O, exist_ok=True)
N = 30
which = sys.argv[1]
V = f"{RT}/variants/reference"
if which == "p006":
    res = json.load(open(f"{O}/p006_runs.json")) if os.path.exists(f"{O}/p006_runs.json") else {}
    for name, port, d, mod in (("reference", 18110, V, "perfect-api"), ("broken-api", 18201, f"{ROOT}/apis/broken-api", "broken_api")):
        if name in res: continue
        rs = []
        for i in range(N):
            svc("start", name, port, d, mod)
            r = p006(port, keep=f"{O}/p006_{name}_{i:02d}.json"); rs.append(r)
        res[name] = rs
        print(name, "verdicts", [r["passed"] for r in rs].count(True), "pass /", N, flush=True)
    json.dump(res, open(f"{O}/p006_runs.json", "w"), indent=1)
else:
    res = {}
    for name, port, d, mod in (("reference", 18110, V, "perfect-api"), ("slow-api", 18202, f"{ROOT}/apis/slow-api", "slow_api")):
        rs = []
        for i in range(N):
            svc("start", name, port, d, mod)
            r = p007(port, raw=f"{O}/p007_{name}_raw.jsonl"); rs.append(r)
            print(name, i, r.get("passed"), round(r.get("p95_ms", -1), 2), round(r.get("success", -1), 4), flush=True)
        res[name] = rs
    json.dump(res, open(f"{O}/p007_runs.json", "w"), indent=1)
