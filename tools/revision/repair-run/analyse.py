import sys,json,re,collections; sys.path.insert(0,'/home/meter-peter/development/driveby/tools/revision/repair-run')
from lib import *
base=json.load(open(OUT/"baseline-measures.json"))
specs=[n for n,_ in json.load(open(OUT/"trial-specs.json"))]
L=[]; agg=collections.defaultdict(lambda: collections.Counter()); rows=[]
for n in specs:
    b=base[n]
    for c in ("C0","C1","C2"):
        r=json.load(open(OUT/"trials"/f"{n}-{c}"/"result.json"))
        a=r.get("after")
        if not a or not a["driveby"]:
            rows.append(f"| {n} | {c} | FAILED/unmeasurable | | | | | | | |"); agg[c]["failed"]+=1; continue
        imp=[p for p in b["driveby"] if not b["driveby"][p] and a["driveby"][p]]
        reg=[p for p in b["driveby"] if b["driveby"][p] and not a["driveby"][p]]
        bs,as_=b["spectral"],a["spectral"]
        dex=as_["valid_media_example_err"]-bs["valid_media_example_err"]
        g=r["gaming"]
        rows.append(f"| {n} | {c} | {sum(b['driveby'].values())}->{sum(a['driveby'].values())} | {','.join(imp) or '-'} | {','.join(reg) or '-'} | {bs['error']}/{bs['warn']} -> {as_['error']}/{as_['warn']} | {bs['valid_media_example_err']}->{as_['valid_media_example_err']} | {b['vacuum']['overall']}->{a['vacuum']['overall']} | {r['oasdiff_breaking']} | {g['placeholder_pattern_hits']}/{g['n_texts_in_duplicated_groups']}/{g['new_or_changed_text_fields']} | {r['wall_s']} |")
        k=agg[c]; k["trials"]+=1; k["improved"]+=len(imp); k["regressed"]+=len(reg); k["trials_with_regression"]+=bool(reg)
        k["principles_passing_before"]+=sum(b['driveby'].values()); k["principles_passing_after"]+=sum(a['driveby'].values())
        k["example_err_introduced"]+=max(dex,0); k["example_err_net"]+=dex; k["breaking"]+=r["oasdiff_breaking"] or 0
        k["trials_with_breaking"]+=bool(r["oasdiff_breaking"]); k["spec_err_delta"]+=as_["error"]-bs["error"]; k["spec_warn_delta"]+=as_["warn"]-bs["warn"]
        k["vac_delta"]+=a["vacuum"]["overall"]-b["vacuum"]["overall"]; k["placeholder"]+=g["placeholder_pattern_hits"]; k["dup_texts"]+=g["n_texts_in_duplicated_groups"]
        k["cost_usd"]+=r["cost_usd"] or 0
out="| spec | cond | DriveBy passed (of 6) | improved | regressed | Spectral err/warn | valid-media-example err | Vacuum score | oasdiff breaking | placeholder hits / texts in dup groups / new-or-changed texts | wall s |\n|---|---|---|---|---|---|---|---|---|---|---|\n"+"\n".join(rows)
out+="\n\n| cond | trials | principles improved | regressions (trials with) | passed before->after (sum) | Spectral example errors introduced (net) | Spectral error delta | warn delta | Vacuum score delta sum | breaking changes (trials with) | placeholder hits | texts in dup groups | cost USD |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
for c in ("C0","C1","C2"):
    k=agg[c]; out+=f"| {c} | {k['trials']} (+{k['failed']} failed) | {k['improved']} | {k['regressed']} ({k['trials_with_regression']}) | {k['principles_passing_before']}->{k['principles_passing_after']} | {k['example_err_introduced']} ({k['example_err_net']}) | {k['spec_err_delta']} | {k['spec_warn_delta']} | {k['vac_delta']} | {k['breaking']} ({k['trials_with_breaking']}) | {k['placeholder']} | {k['dup_texts']} | {k['cost_usd']:.2f} |\n"
open(OUT/"tables.md","w").write(out); print(out)
# consistency
res=json.load(open(OUT/"consistency/p006-results.json"))
def norm(e): return re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+Z?|\b\d+\b","#",e)
def fs(k): return {(o,norm(e)) for o,x in res[k]["ops"].items() for e in x["errors"]}
cl=[]
for a,b in (("original-1","degraded-1"),("original-1","revised-1"),("original-1","original-2"),("degraded-1","revised-1")):
    A,B=fs(a),fs(b); cl.append((a,b,len(A),len(B),sorted(B-A),sorted(A-B)))
with open(OUT/"consistency/p006-diff.md","w") as f:
    for a,b,na,nb,new,gone in cl:
        f.write(f"### {a} -> {b}: {na} -> {nb} normalised (op, finding) pairs; {len(new)} new, {len(gone)} gone\nNEW:\n"+"\n".join(f"- {o}: {e[:230]}" for o,e in new)+"\nGONE:\n"+"\n".join(f"- {o}: {e[:230]}" for o,e in gone)+"\n\n")
print(open(OUT/"consistency/p006-diff.md").read()[:6000])
