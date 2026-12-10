import json, glob, re
O = "/home/meter-peter/development/driveby/results/revision-2026-12/runtime/task1"
S = json.load(open(f"{O}/summary.json"))
def stkeys(v):
    d = json.load(open(glob.glob(f"{O}/st_{v}/json-*.json")[0]))
    return {(f["code"], f["title"], op) for f in d["failures"] for op in f["operations"]}, d
ref, _ = stkeys("reference")
sig = {"a_wrong_type": 'is not of type "number"', "a2_wrong_type_by_id": 'is not of type "number"', "b_missing_field": '"id" is a required', "e_content_type": "Undocumented Content-Type"}
print("| variant | DriveBy verdict (auth) | DriveBy op-level new warnings (auth) | DriveBy (no auth): verdict / ops changed | Schemathesis new (code,title,op) vs reference | ST fault-specific message | ST wall s | DB wall s |")
for v, r in S.items():
    k, _ = stkeys(v)
    new = sorted(k - ref); gone = sorted(ref - k)
    txt = open(f"{O}/st_{v}/stdout.txt").read()
    msg = txt.count(sig[v]) if v in sig else "-"
    refd = S["reference"]
    def diff(m):
        out = []
        for op, o in r[m]["ops"].items():
            b = refd[m]["ops"][op]
            if o != b: out.append(f'{op}: {b["status"]}/{b["code"]}/{len(b["errors"])}w -> {o["status"]}/{o["code"]}/{len(o["errors"])}w')
        return out
    print(f"| {v} | {'pass' if r['driveby_auth']['passed'] else 'FAIL'} | {diff('driveby_auth')} | {'pass' if r['driveby_noauth']['passed'] else 'FAIL'} / {diff('driveby_noauth')} | new={[(c,t,o) for c,t,o in new]} gone={[(c,t,o) for c,t,o in gone]} | {msg} | {r['st']['wall_s']} | {r['driveby_auth']['wall_s']} |")
