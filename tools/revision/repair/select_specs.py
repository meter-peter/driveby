#!/usr/bin/env python3
"""Select candidate specs from APIs.guru: OpenAPI 3.x, distinct providers, <=60 ops,
single-file (no external $ref). Shuffles with fixed seed; writes candidates.json.
Strict-failure filtering is done afterwards by run_select.sh with the DriveBy CLI."""
import json, random, sys, urllib.request, os
SEED = 20261210
out = sys.argv[1]
lst = json.load(open(sys.argv[2]))
items = []
for key, api in lst.items():
    v = api["versions"][api["preferred"]]
    if not v.get("openapiVer", "").startswith("3."): continue
    prov = key.split(":")[0]
    items.append((key, prov, v["swaggerUrl"]))
items.sort()
random.Random(SEED).shuffle(items)
seen, cands = set(), []
def ext_ref(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "$ref" and isinstance(v, str) and not v.startswith("#"): return True
            if ext_ref(v): return True
    elif isinstance(o, list): return any(ext_ref(x) for x in o)
    return False
for key, prov, url in items:
    if prov in seen or "petstore" in key.lower(): continue
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 (research)"}), timeout=20).read()
        spec = json.loads(raw)
    except Exception as e:
        continue
    ops = sum(1 for p in spec.get("paths", {}).values() if isinstance(p, dict) for m in p if m in ("get","put","post","delete","patch","head","options","trace"))
    if ops < 5 or ops > 60 or len(raw) > 400_000 or ext_ref(spec): continue
    seen.add(prov)
    cands.append({"key": key, "provider": prov, "url": url, "ops": ops, "bytes": len(raw)})
    if len(cands) >= 45: break
json.dump({"seed": SEED, "candidates": cands}, open(out, "w"), indent=1)
print(len(cands))
