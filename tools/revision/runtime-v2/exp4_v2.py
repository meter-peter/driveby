import sys, json; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime-v2")
from lib_v2 import *
O = f"{OUT}/task3"; os.makedirs(O, exist_ok=True)
R = 5
cells = [(10, "15s", d) for d in (0, 100, 200, 300)] + [(10, "15s", d) for d in map(int, os.environ.get("EXTRA_DELAYS", "").split())]  # reduced grid per editor time constraint; EXTRA_DELAYS = optional boundary probe
f = f"{O}/p007_sweep_runs.jsonl"
done = set()
if os.path.exists(f):
    for l in open(f): j = json.loads(l); done.add((j["users"], j["dur"], j["delay"], j["rep"]))
for (u, dur, dl) in cells:
    for rep in range(R):
        if (u, dur, dl, rep) in done: continue
        svc("start", "delay", 18106, f"{RT}/variants/delay", "perfect-api", dl)
        r = p007(18106, users=u, dur=dur, p95="200ms")
        r.update(users=u, dur=dur, delay=dl, rep=rep)
        open(f, "a").write(json.dumps(r) + "\n")
        print(u, dur, dl, rep, r.get("passed"), round(r.get("p95_ms", -1), 1), round(r.get("success", -1), 4), flush=True)
