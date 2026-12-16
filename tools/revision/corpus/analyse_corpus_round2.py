#!/usr/bin/env python3 -I
"""Supplementary corpus analysis for the co-author review of the revision (2026-12-16).
Uses the v3.3.0 reports in static-v2/corpus (same 155 validated specs as corpus/).
Outputs: sampling frame, failures by size tercile and kind, lenient-threshold sensitivity
(100/90/80/70 %), which checks the lenient rule forgives, converted vs native."""
import csv, json, glob, os, collections, statistics as st
R='/home/meter-peter/development/driveby/results/revision-2026-12'
B=f'{R}/corpus'; N=f'{R}/static-v2/corpus'
rows=list(csv.DictReader(open(f'{B}/sample.csv')))
ana=json.load(open(f'{B}/analysis.json'))
meta=json.load(open(f'{B}/sample-meta.json'))
OUT={}
# --- sampling frame
prim=[r for r in rows if r['group']=='primary']; sup=[r for r in rows if r['group']=='supp31']
pp=set(r['provider'] for r in prim); sp=[r['provider'] for r in sup]
OUT['sampling']=dict(providers_with_3x=meta.get('providers_with_3x'), eligible_specs_3x=meta.get('eligible_specs_3x'),
  n_primary=len(prim), primary_distinct_providers=len(pp), primary_versions=dict(collections.Counter(r['openapi'][:3] for r in prim)),
  n_supp31=len(sup), supp31_distinct_providers=len(set(sp)), supp31_providers_also_in_primary=len(set(sp)&pp),
  supp31_specs_whose_provider_in_primary=sum(p in pp for p in sp),
  combined_distinct_providers=len(pp|set(sp)), skipped=meta.get('skipped'))
# --- per-spec records
def latest(d):
    fs=sorted(glob.glob(f'{d}/validation-report-*.json')); return fs[-1] if fs else None
recs=[]
for r in rows:
    id=os.path.basename(r['file'])[:-5]
    size=os.path.getsize(f"{B}/{r['file']}")
    spec=json.load(open(f"{B}/{r['file']}")); o0=(spec['info'].get('x-origin') or [{}])[0]
    origin='converted' if ('converter' in o0 or o0.get('format') not in ('openapi',)) else 'native-3.x'
    fn=latest(f'{N}/{id}')
    rec=dict(id=id,group=r['group'],provider=r['provider'],size=size,origin=origin,ver='3.1' if r['openapi'].startswith('3.1') else '3.0',
             rep=json.load(open(fn)) if fn else None, old=os.path.exists(f'{B}/reports/{id}/validation-report-latest.json'))
    recs.append(rec)
ts=sorted(r['size'] for r in recs); t1,t2=ts[len(ts)//3],ts[2*len(ts)//3]
for r in recs: r['tercile']='small' if r['size']<=t1 else 'medium' if r['size']<=t2 else 'large'
OUT['tercile_bounds_bytes']=[t1,t2]
OUT['tercile_size_ranges_bytes']={t:[min(r['size'] for r in recs if r['tercile']==t),max(r['size'] for r in recs if r['tercile']==t)] for t in ('small','medium','large')}
V=[r for r in recs if r['rep']]
OUT['validated_v330']=len(V); OUT['validated_old']=sum(r['old'] for r in recs)
OUT['same_set_as_old']=sorted(r['id'] for r in recs if bool(r['rep'])!=r['old'])
# failure kinds, taken from the original corpus classification (outcome per spec is in analysis? recompute from old stderr)
exitc={l.split()[0]:l.split()[1] for l in open(f'{B}/reports/exit-codes.txt') if len(l.split())==2}
def kind(r):
    err=open(f"{B}/reports/{r['id']}/stderr.log",errors='replace').read()
    if r['id'] in ('d7f18eab70_daniweb.com','90e53c35ff_stream-io-api.com','177da46088_meshery.local','2905c3534e_personio.de_personnel'): return 'memory'
    return 'stack overflow' if 'stack overflow' in err else 'memory' if ('out of memory' in err or exitc.get(r['id'])=='137') else 'loader rejection'
F=[r for r in recs if not r['old']]
OUT['failures_by_tercile_and_kind']={t:dict(collections.Counter(kind(r) for r in F if r['tercile']==t)) for t in ('small','medium','large')}
OUT['failures_total_by_kind']=dict(collections.Counter(kind(r) for r in F))
OUT['failures_by_group_and_kind']={g:dict(collections.Counter(kind(r) for r in F if r['group']==g)) for g in ('primary','supp31')}
# --- scores
def checks(q): return q['Details'].get('checks') or {}
def score(r,thr=1.0):
    p=0; n=0
    for q in r['rep']['principles']:
        n+=1; ch=checks(q)
        if thr>=1.0 or not ch: p+=q['Passed']
        else: p+= (sum(ch.values())/len(ch)>=thr)
    return p/n
mean=lambda xs: round(st.mean(xs),3)
OUT['strict_principle_vs_allchecks_mismatch']=sum((q['Passed'] != all(checks(q).values())) for r in V for q in r['rep']['principles'] if checks(q))
sens={}
for thr in (1.0,0.9,0.8,0.7):
    sc=[score(r,thr) for r in V]
    perp=collections.Counter()
    for r in V:
        for q in r['rep']['principles']:
            ch=checks(q); ok=q['Passed'] if (thr>=1.0 or not ch) else sum(ch.values())/len(ch)>=thr
            perp[q['Principle']['id']]+=ok
    sens[f'{int(thr*100)}%']=dict(mean_score=mean(sc), median=st.median(sc), hist=dict(sorted(collections.Counter(round(x*6) for x in sc).items())),
        pass_counts=dict(sorted(perp.items())), all6=sum(x==1 for x in sc))
OUT['lenient_sensitivity']=sens
# which failed checks are forgiven at 80 %: principles that fail strictly but pass at 80 %
forg=collections.Counter(); forgp=collections.Counter()
for r in V:
    for q in r['rep']['principles']:
        ch=checks(q)
        if ch and not q['Passed'] and sum(ch.values())/len(ch)>=0.8:
            forgp[q['Principle']['id']]+=1
            for k,v in ch.items():
                if not v: forg[f"{q['Principle']['id']}: {k}"]+=1
OUT['forgiven_at_80']=dict(principles=dict(forgp), failed_checks=dict(forg.most_common()))
OUT['checks_per_principle']={pid:sorted(collections.Counter(len(checks(q)) for r in V for q in r['rep']['principles'] if q['Principle']['id']==pid).items()) for pid in ('P001','P002','P003','P004','P005','P008')}
# --- strata on v3.3.0 reports
strat={}
for name,key in (('version',lambda r:r['ver']),('size_tercile',lambda r:r['tercile']),('origin',lambda r:r['origin'])):
    strat[name]={g:dict(n_all=sum(key(r)==g for r in recs), n_validated=sum(key(r)==g for r in V),
                        strict=mean([score(r) for r in V if key(r)==g]), lenient80=mean([score(r,0.8) for r in V if key(r)==g]))
                 for g in sorted(set(key(r) for r in recs))}
OUT['strata_v330']=strat
OUT['converted_by_group']=dict(collections.Counter((r['group'],r['origin']) for r in recs).items()) if False else {f'{g}/{o}':n for (g,o),n in collections.Counter((r['group'],r['origin']) for r in recs).items()}
OUT['converted_formats']=dict(collections.Counter(((json.load(open(f"{B}/{row['file']}"))['info'].get('x-origin') or [{}])[0].get('format','?')) for row in rows if True))
json.dump(OUT,open(f'{R}/corpus/analysis-round2.json','w'),indent=1)
print(json.dumps(OUT,indent=1))
