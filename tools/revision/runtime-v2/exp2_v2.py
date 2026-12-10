import sys, json; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime-v2")
from lib_v2 import *
ports = dict(l.split() for l in open(f"{RT}/ports.txt"))
NO404 = f"{RT}/variants/openapi_no404.json"
O = f"{OUT}/task2"; os.makedirs(O, exist_ok=True)
def run(v, spec, tag, n=1):
    out = []
    for i in range(n):
        svc("start", v, int(ports[v]), f"{RT}/variants/{v}")
        r = p006(int(ports[v]), spec=spec, keep=f"{O}/{tag}_{i}.json")
        out.append({"passed": r["passed"], "ops": {k: (o["status"], o["code"], len(o["errors"])) for k, o in r["ops"].items() if "{product_id}" in k}})
    return out
res = {}
res["reference_refspec"] = run("reference", SPEC, "reference_refspec")
res["empty_refspec"] = run("g_empty_store", SPEC, "empty_refspec")
res["empty_no404spec"] = run("g_empty_store", NO404, "empty_no404spec")
res["reference_no404spec"] = run("reference", NO404, "reference_no404spec")
res["seeded_refspec"] = run("h_seeded", SPEC, "seeded_refspec", 10)
res["seeded_no404spec"] = run("h_seeded", NO404, "seeded_no404spec", 10)
res["seeded_missingfield"] = run("h2_seeded_missing_by_id", SPEC, "seeded_missingfield", 10)
json.dump(res, open(f"{O}/summary.json", "w"), indent=1)
for k, v in res.items():
    print(k)
    from collections import Counter
    c = Counter(); P = Counter()
    for r in v:
        P[r["passed"]] += 1
        c[tuple(sorted((o, *s) for o, s in r["ops"].items()))] += 1
    print("  passed:", dict(P))
    for pat, n in c.items(): print("  ", n, [f"{o.split()[0]}->{s}/{c_}/{w}w" for o, s, c_, w in pat])
