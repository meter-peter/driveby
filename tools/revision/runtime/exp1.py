import sys, json; sys.path.insert(0, "/home/meter-peter/development/driveby/tools/revision/runtime")
from lib import *; from st import schemathesis
ports = dict(l.split() for l in open(f"{RT}/ports.txt"))
O = f"{OUT}/task1"; os.makedirs(O, exist_ok=True)
variants = sys.argv[1:] or ["reference","a_wrong_type","a2_wrong_type_by_id","b_missing_field","c_auth_bypass","d_auth_500","e_content_type","f_value_drift"]
res = json.load(open(f"{O}/summary.json")) if sys.argv[1:] else {}
for v in variants:
    port = int(ports[v]); d = f"{RT}/variants/{v}"
    r = {}
    for mode, auth in (("auth", True), ("noauth", False)):
        svc("start", v, port, d)
        r[f"driveby_{mode}"] = p006(port, auth=auth, keep=f"{O}/driveby_{v}_{mode}.json")
    svc("start", v, port, d)
    s = schemathesis(port, SPEC, f"{O}/st_{v}")
    r["st"] = s
    res[v] = r
    print(v, "driveby auth:", r["driveby_auth"].get("passed"), "st failures:", len(s.get("failures", [])), s["wall_s"], flush=True)
json.dump(res, open(f"{O}/summary.json", "w"), indent=1, default=list)
