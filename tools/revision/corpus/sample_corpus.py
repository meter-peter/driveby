#!/usr/bin/env python3
"""Stratified-by-provider sample of APIs.guru OpenAPI 3.x specs (R1.6/R2.3 revision).

Usage: sample_corpus.py OUTDIR [--seed N] [--n 150]
Reads OUTDIR/list.json (APIs.guru v2 list, fetched beforehand), picks ONE preferred-version
OpenAPI 3.x spec per provider (provider = info.x-providerName), shuffles providers with a
fixed seed, downloads specs in shuffled order until N parse as JSON with an `openapi` field.
Also downloads (supplementary) all 3.1.x specs in the registry.
"""
import json, random, sys, os, urllib.request, hashlib, argparse, csv

ap = argparse.ArgumentParser()
ap.add_argument("outdir"); ap.add_argument("--seed", type=int, default=20261210)
ap.add_argument("--n", type=int, default=150)
a = ap.parse_args()
out = a.outdir
specs_dir = os.path.join(out, "specs"); os.makedirs(specs_dir, exist_ok=True)
lst = json.load(open(os.path.join(out, "list.json")))

def pref(key):
    e = lst[key]; v = e["versions"][e["preferred"]]
    return e["preferred"], v

by_prov = {}
for key in sorted(lst):               # sorted => deterministic
    ver, v = pref(key)
    if str(v.get("openapiVer", "")).startswith("3"):
        prov = v["info"].get("x-providerName", key.split(":")[0])
        by_prov.setdefault(prov, []).append(key)

rng = random.Random(a.seed)
provs = sorted(by_prov)
rng.shuffle(provs)
choice = {p: rng.choice(by_prov[p]) for p in provs}   # one spec per provider, fixed seed

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sdt-revision-corpus/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()

def get(key, group):
    ver, v = pref(key)
    url = v["swaggerUrl"]  # APIs.guru: JSON url of the (OpenAPI) spec
    fn = hashlib.sha1(key.encode()).hexdigest()[:10] + "_" + key.replace(":", "_").replace("/", "_")[:60] + ".json"
    path = os.path.join(specs_dir, fn)
    try:
        if not os.path.exists(path):
            data = fetch(url); json.loads(data)
            open(path, "wb").write(data)
        d = json.load(open(path))
        if "openapi" not in d: return None, "no openapi field"
    except Exception as ex:
        return None, repr(ex)[:120]
    return dict(group=group, provider=v["info"].get("x-providerName", key.split(":")[0]), key=key, version=ver,
                openapi=d["openapi"], url=url, file=os.path.relpath(path, out),
                title=v["info"].get("title", ""), x_origin=json.dumps(v["info"].get("x-origin", ""))[:0] or "",
                registry_added=v.get("added", ""), registry_updated=v.get("updated", ""),
                sha256=hashlib.sha256(open(path, "rb").read()).hexdigest()), None

rows, skipped = [], []
for p in provs:
    if len(rows) >= a.n: break
    r, err = get(choice[p], "primary")
    if r: rows.append(r)
    else: skipped.append((p, choice[p], err))

# supplementary: every 3.1.x spec in registry
supp = []
for key in sorted(lst):
    ver, v = pref(key)
    if str(v.get("openapiVer", "")).startswith("3.1"):
        r, err = get(key, "supp31")
        if r: supp.append(r)
        else: skipped.append(("(3.1)", key, err))

cols = list(rows[0].keys())
with open(os.path.join(out, "sample.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows + supp)
json.dump(dict(seed=a.seed, n_target=a.n, providers_with_3x=len(by_prov), eligible_specs_3x=sum(map(len, by_prov.values())),
               n_primary=len(rows), n_supp31=len(supp), skipped=skipped,
               list_json_sha256=hashlib.sha256(open(os.path.join(out, "list.json"), "rb").read()).hexdigest()),
          open(os.path.join(out, "sample-meta.json"), "w"), indent=1)
print(len(rows), len(supp), len(skipped))
