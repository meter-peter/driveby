#!/usr/bin/env python3
"""Task 2: pick version pairs (consecutive commits modifying the same openapi.yaml) from the APIs.guru history, seed 42,
at most one pair per provider, blobs < 1.5 MB, until 30 pairs materialised. Writes pairs/<id>/{old,new}.yaml + pairs.json."""
import random, subprocess, json, collections
from pathlib import Path
W = Path(__file__).resolve().parents[3] / "results/revision-2026-12/static-baseline/task2-work"
REPO = W / "repo.git"
hist = collections.defaultdict(list)   # path -> [(commit, date)] newest first
cur = None
for line in (W / "hist.txt").read_text().splitlines():
    if line.startswith("C "): _, c, d = line.split(); cur = (c, d)
    elif line.startswith("M\t") and line.endswith("/openapi.yaml"): hist[line.split("\t")[1]].append(cur)
byprov = collections.defaultdict(list)
for p, h in hist.items():
    if len(h) >= 2: byprov[p.split("/")[1]].append(p)
rng = random.Random(42)
provs = sorted(byprov); rng.shuffle(provs)
def git(*a): return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True)
out = []; tried = 0
for prov in provs:
    if len(out) >= 30: break
    paths = sorted(byprov[prov]); rng.shuffle(paths)
    for p in paths[:3]:
        h = hist[p]; i = rng.randrange(len(h) - 1)
        (cn, dn), (co, do) = h[i], h[i + 1]
        tried += 1
        old = git("show", f"{co}:{p}"); new = git("show", f"{cn}:{p}")
        if old.returncode or new.returncode or max(len(old.stdout), len(new.stdout)) > 1_500_000 or old.stdout == new.stdout: continue
        pid = f"pair{len(out)+1:02d}"
        d = W / "pairs" / pid; d.mkdir(parents=True, exist_ok=True)
        (d / "old.yaml").write_bytes(old.stdout); (d / "new.yaml").write_bytes(new.stdout)
        out.append({"id": pid, "provider": prov, "path": p, "old_commit": co, "old_date": do, "new_commit": cn, "new_date": dn,
                    "old_bytes": len(old.stdout), "new_bytes": len(new.stdout), "n_commits_for_path": len(h)})
        break
(W / "pairs.json").write_text(json.dumps(out, indent=1)); print(len(out), "pairs from", tried, "tries;", len(provs), "providers available")
