import sys, json; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime")
from lib import *; from st import schemathesis
from collections import Counter
O = f"{OUT}/task1/st_repeat"; os.makedirs(O, exist_ok=True)
sets = []
for i in range(5):
    svc("start", "reference", 18110, f"{RT}/variants/reference")
    r = schemathesis(18110, SPEC, f"{O}/run{i}")
    k = sorted({(f["code"], f["title"], op) for f in r["failure_raw"] for op in f["operations"]})
    sets.append(k); print(i, len(k), r["wall_s"], r["test_cases"], flush=True)
c = Counter(x for s in sets for x in s)
print("distinct findings", len(c), "stable in all 5:", sum(1 for v in c.values() if v == 5))
json.dump({"sets": sets, "counts": [[list(k), v] for k, v in c.items()]}, open(f"{O}/summary.json", "w"), indent=1)
for k, v in c.items():
    if v != 5: print(v, k)
