"""P007 threshold sweep under three further configurations (co-author review 2026-12-16; R1.7).
Delays relative to the threshold T: 0, T-100, T-3, T-2, T, T+100 ms; 5 repetitions per cell.
A: 50 users, 15 s, T=200 ms (higher load)   B: 10 users, 15 s, T=500 ms (other threshold)
C: 10 users, 60 s, T=200 ms (longer window)"""
import sys, json, os; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime-v3")
from lib_v2 import *
O = f"{OUT}/task3b"; os.makedirs(O, exist_ok=True); os.makedirs("/tmp/rt", exist_ok=True)
R = 5
CONF = [("A", 50, "15s", 200), ("B", 10, "15s", 500), ("C", 10, "60s", 200)]
f = f"{O}/p007_sweep_configs.jsonl"
done = set()
if os.path.exists(f):
    for l in open(f): j = json.loads(l); done.add((j["conf"], j["delay"], j["rep"]))
for (c, u, dur, T) in CONF:
    for dl in (0, T - 100, T - 3, T - 2, T, T + 100):
        for rep in range(R):
            if (c, dl, rep) in done: continue
            svc("start", "delay", 18106, f"{RT}/variants/delay", "perfect-api", dl)
            r = p007(18106, users=u, dur=dur, p95=f"{T}ms")
            r.update(conf=c, users=u, dur=dur, threshold_ms=T, delay=dl, rep=rep)
            open(f, "a").write(json.dumps(r) + "\n")
            print(c, u, dur, T, dl, rep, r.get("passed"), round(r.get("p95_ms", -1), 1), round(r.get("success", -1), 4), flush=True)
svc("stop", "delay")
print("DONE", flush=True)
