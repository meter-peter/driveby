#!/usr/bin/env python3 -I
"""Check-level regressions per repair trial (co-author review 2026-12-16):
a check that passed in the original specification and fails after revision."""
import json, glob, os, collections
B='/home/meter-peter/development/driveby/results/revision-2026-12/repair'
def checks(d):
    fs=sorted(glob.glob(f'{d}/driveby/validation-report-*.json'))
    if not fs: return None
    r=json.load(open(fs[-1])); out={}
    for q in r['principles']:
        for k,v in (q['Details'].get('checks') or {}).items(): out[(q['Principle']['id'],k)]=v
    return out
res={}
for t in sorted(glob.glob(f'{B}/raw/*-C[012]')):
    name=os.path.basename(t); spec=name.rsplit('-',1)[0]
    b=checks(f'{B}/raw/{spec}-baseline'); a=checks(t)
    if b is None or a is None: res[name]='missing'; continue
    reg=[f'{p}: {k}' for (p,k),v in b.items() if v and a.get((p,k)) is False]
    imp=sum(1 for (p,k),v in b.items() if not v and a.get((p,k)) is True)
    res[name]=dict(regressed_checks=reg, improved_checks=imp, failed_before=sum(not v for v in b.values()), failed_after=sum(not v for v in a.values()))
json.dump(res,open(f'{B}/check-regressions.json','w'),indent=1)
for k,v in res.items(): print(k, v if isinstance(v,str) else (len(v['regressed_checks']), v['regressed_checks'], v['improved_checks'], v['failed_before'],'->',v['failed_after']))
