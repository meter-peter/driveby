import json, statistics as st
from collections import defaultdict
O = "/home/meter-peter/development/driveby/results/revision-2026-12/runtime-v2/task3"
def q(xs):
    xs = sorted(xs); n = len(xs)
    qs = st.quantiles(xs, n=4, method="inclusive")
    return f"median {st.median(xs):.2f}, IQR [{qs[0]:.2f}, {qs[2]:.2f}], min {xs[0]:.2f}, max {xs[-1]:.2f}"
out = []
d = json.load(open(f"{O}/p007_runs.json"))
for n, rs in d.items():
    ok = [r for r in rs if "passed" in r]
    out.append(f"### P007 repeat, {n}: N={len(rs)} ({len(ok)} parsed)")
    out.append(f"- verdict pass {sum(r['passed'] for r in ok)}/{len(ok)}; verdict flip rate (minority share) {min(sum(r['passed'] for r in ok), len(ok)-sum(r['passed'] for r in ok))/len(ok):.3f}")
    out.append(f"- P95 ms: {q([r['p95_ms'] for r in ok])}")
    out.append(f"- P50 ms: {q([r['p50_ms'] for r in ok])}; P99 ms: {q([r['p99_ms'] for r in ok])}")
    out.append(f"- success rate (as computed by DriveBy): {q([r['success']*100 for r in ok])} (%); total requests {sorted(set(r['total'] for r in ok))}; failure messages: {sorted(set(r['message'] for r in ok))}")
# sweep
rows = [json.loads(l) for l in open(f"{O}/p007_sweep_runs.jsonl")]
cells = defaultdict(list)
for r in rows:
    if "p95_ms" in r: cells[(r["users"], r["dur"], r["delay"])].append(r)
THR = (200,)
out.append("\n### P007 sweep (5 repeats per cell; verdict recomputed per threshold from measured P95 and DriveBy-computed success rate >= 99%)")
out.append("| users | dur | delay ms | n | P95 median [min, max] ms | success% (min..max) | " + " | ".join(f"pass@{t}ms (P95 only / with success)" for t in THR) + " |")
out.append("|---|---|---|---|---|---|" + "---|" * len(THR))
near = defaultdict(lambda: [0, 0, 0]); allc = defaultdict(lambda: [0, 0])
for k in sorted(cells):
    rs = cells[k]; p = [r["p95_ms"] for r in rs]; s = [r["success"] for r in rs]
    row = f"| {k[0]} | {k[1]} | {k[2]} | {len(rs)} | {st.median(p):.1f} [{min(p):.1f}, {max(p):.1f}] | {min(s)*100:.1f}..{max(s)*100:.1f} |"
    for t in THR:
        a = [x <= t for x in p]; b = [(x <= t) and (y >= 0.99) for x, y in zip(p, s)]
        flapA = 0 < sum(a) < len(a); flapB = 0 < sum(b) < len(b)
        row += f" {sum(a)}/{len(a)}{'*' if flapA else ''} / {sum(b)}/{len(b)}{'*' if flapB else ''} |"
        allc[t][0] += 1; allc[t][1] += flapA
        if abs(st.median(p) - t) <= 0.2 * t:
            near[t][0] += 1; near[t][1] += flapA; 
    out.append(row)
out.append("\n(* = verdicts differ across the 5 repeats = flapping)\n")
out.append("| threshold ms | cells | flapping cells (P95-only verdict) | cells with median P95 within +-20% of threshold | of which flapping |")
out.append("|---|---|---|---|---|")
for t in THR: out.append(f"| {t} | {allc[t][0]} | {allc[t][1]} | {near[t][0]} | {near[t][1]} |")
open("/tmp/rt/t3_v2.md", "w").write("\n".join(out)); print("\n".join(out))
