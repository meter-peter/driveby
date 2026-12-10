import sys, json; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime-v2")
from lib_v2 import *
O = f"{OUT}/g4"; os.makedirs(O, exist_ok=True)
BD = f"{ROOT}/apis/bad-docs-api"; BDS = f"{OUT}/g4/baddocs_served_openapi.json"
cases = [("baddocs_impl__baddocs_spec", "baddocs", 18203, BD, "bad_docs_api", BDS),
         ("reference_impl__baddocs_spec", "reference", 18110, f"{RT}/variants/reference", "perfect-api", BDS)]
res = {}
for tag, name, port, d, mod, spec in cases:
    res[tag] = {}
    for mode, auth in (("auth", True), ("noauth", False)):
        svc("start", name, port, d, mod)
        r = p006(port, spec=spec, auth=auth, keep=f"{O}/{tag}_{mode}.json"); res[tag][mode] = r
        print(tag, mode, "exit", r["exit"], "passed", r.get("passed"), r.get("stderr", "")[:200])
        for k, o in r.get("ops", {}).items(): print("   ", k, o["status"], o["code"], o["errors"][:2])
json.dump(res, open(f"{O}/summary.json", "w"), indent=1)
