#!/usr/bin/env python3 -I
import csv,json,glob,os,collections,random,statistics as st
B='/home/meter-peter/development/driveby/results/revision-2026-12/corpus'
OLD='/home/meter-peter/development/driveby/results/apisguru-rerun/summary.json'
rows=list(csv.DictReader(open(f'{B}/sample.csv')))
exitc={l.split()[0]:l.split()[1] for l in open(f'{B}/reports/exit-codes.txt') if len(l.split())==2}
OUT={}; recs=[]
for r in rows:
    id=os.path.basename(r['file'])[:-5]; r['id']=id
    size=os.path.getsize(f"{B}/{r['file']}"); r['size']=size
    spec=json.load(open(f"{B}/{r['file']}")); o=spec['info'].get('x-origin') or [{}]
    o0=o[0]; r['origin']='converted' if ('converter' in o0 or o0.get('format') not in ('openapi',)) else 'native-3.x'
    r['ver']='3.1' if r['openapi'].startswith('3.1') else '3.0'
    rp=f'{B}/reports/{id}/validation-report-latest.json'
    if os.path.exists(rp):
        r['outcome']='validated'; r['rep']=json.load(open(rp))
    else:
        err=open(f'{B}/reports/{id}/stderr.log',errors='replace').read()
        r['outcome']=('crash: stack overflow' if 'stack overflow' in err else 'crash: out of memory / resource limit' if ('out of memory' in err or exitc.get(id)=='137') else 'loader error (spec rejected)')
        if r['id'] in ('d7f18eab70_daniweb.com','90e53c35ff_stream-io-api.com','177da46088_meshery.local','2905c3534e_personio.de_personnel'): r['outcome']='crash: out of memory / resource limit'
    recs.append(r)
ts=sorted(r['size'] for r in rows); t1,t2=ts[len(ts)//3],ts[2*len(ts)//3]
for r in recs: r['tercile']='small' if r['size']<=t1 else 'medium' if r['size']<=t2 else 'large'
V=[r for r in recs if r['outcome']=='validated']
OUT['n_total']=len(recs); OUT['outcomes']=collections.Counter(r['outcome'] for r in recs)
OUT['outcomes_by_group']={g:collections.Counter(r['outcome'] for r in recs if r['group']==g) for g in ('primary','supp31')}
OUT['tercile_bounds_bytes']=[t1,t2]
OUT['outcome_by_tercile']={t:collections.Counter(r['outcome'] for r in recs if r['tercile']==t) for t in('small','medium','large')}
OUT['median_size_validated']=st.median(r['size'] for r in V)
for r in recs:
    if r['outcome']!='validated': pass
def prin(rs):
    c=collections.defaultdict(lambda:[0,0])
    for r in rs:
        for p in r['rep']['principles']:
            c[p['Principle']['id']][0 if p['Passed'] else 1]+=1
    return {k:dict(pass_=v[0],fail=v[1],rate=round(v[0]/(v[0]+v[1]),3)) for k,v in sorted(c.items())}
def chk(rs):
    c=collections.defaultdict(lambda:[0,0])
    for r in rs:
        for p in r['rep']['principles']:
            for k,v in (p['Details'].get('checks') or {}).items(): c[(p['Principle']['id'],k)][0 if v else 1]+=1
    return {f'{k[0]}: {k[1]}':dict(pass_=v[0],fail=v[1],rate=round(v[0]/(v[0]+v[1]),3)) for k,v in sorted(c.items())}
def score(r,lenient=False):
    n=p=0
    for q in r['rep']['principles']:
        ch=q['Details'].get('checks') or {}
        if lenient: 
            if ch: n+=1; p+= (sum(ch.values())/len(ch)>=0.8)
            else: n+=1; p+=q['Passed']
        else: n+=1; p+=q['Passed']
    return p/n
OUT['per_principle']=prin(V); OUT['per_check']=chk(V)
sd=lambda xs:dict(n=len(xs),mean=round(st.mean(xs),3),median=round(st.median(xs),3),min=round(min(xs),3),max=round(max(xs),3),hist=dict(sorted(collections.Counter(round(x,2) for x in xs).items()))) if xs else {}
OUT['score_strict']=sd([score(r) for r in V]); OUT['score_lenient80']=sd([score(r,True) for r in V])
strat={}
for name,key in (('version',lambda r:r['ver']),('size_tercile',lambda r:r['tercile']),('origin',lambda r:r['origin']),('group',lambda r:r['group'])):
    strat[name]={}
    for g in sorted(set(key(r) for r in V)):
        rs=[r for r in V if key(r)==g]; strat[name][g]=dict(n=len(rs),per_principle={k:v['rate'] for k,v in prin(rs).items()},mean_score=round(st.mean(score(r) for r in rs),3),mean_lenient=round(st.mean(score(r,True) for r in rs),3))
OUT['stratified']=strat
OUT['n_by_stratum_all']={n:dict(collections.Counter(f(r) for r in recs)) for n,f in (('version',lambda r:r['ver']),('tercile',lambda r:r['tercile']),('origin',lambda r:r['origin']))}
# old
old=json.load(open(OLD)); OUT['old_registry_order_70']={k:round(v['pass']/(v['pass']+v['fail']),3) for k,v in old['per_principle'].items()}; OUT['old_n']=old['total_apis']
# severity
crit={'P001','P002','P003','P004','P005'}
def gate(r,critset): return all(q['Passed'] for q in r['rep']['principles'] if q['Principle']['id'] in critset)
OUT['severity']=dict(
 gate_pass_as_shipped=sum(gate(r,crit) for r in V),
 gate_pass_P002_P004_as_warnings=sum(gate(r,{'P001','P005'}) for r in V),
 gate_pass_only_P001=sum(gate(r,{'P001'}) for r in V),
 principle_pass_fail_depends_on_severity='no: Passed is computed per principle; severity only enters summary counts and status (all %d status=failed)'%len(V),
 any_status_not_failed=sum(r['rep']['status']!='failed' for r in V),
 strict_all6_pass=sum(score(r)==1 for r in V), lenient_all6_pass=sum(score(r,True)==1 for r in V))
json.dump(OUT,open(f'{B}/analysis.json','w'),indent=1,default=dict)
# sheet
random.seed(20261210)
fails=[]
for r in V:
    for p in r['rep']['principles']:
        if not p['Passed']:
            for k,v in (p['Details'].get('checks') or {}).items():
                if not v: fails.append((r,p,k))
byp=collections.defaultdict(list)
for f in fails: byp[f[1]['Principle']['id']].append(f)
ids=sorted(byp); sel=[]; quota=40//len(ids); extra=40-quota*len(ids)
for i,pid in enumerate(ids):
    k=quota+(1 if i<extra else 0); sel+=random.sample(byp[pid],min(k,len(byp[pid])))
w=csv.writer(open(f'{B}/manual-validation-sheet.csv','w',newline=''))
w.writerow(['n','spec_id','provider','version','principle','failed_check','tool_message_excerpt','provisional_label','provisional_justification','rater1','rater2'])
for i,(r,p,k) in enumerate(sel,1):
    msgs=[m for m in (p['Details'].get('messages') or []) if k.split(':')[0][:25] in m] or [p['Message']]
    ex=str(msgs[0]).replace('\n',' ')[:260]
    w.writerow([i,r['id'],r['provider'],r['openapi'],p['Principle']['id'],k,ex,'','','',''])
print(json.dumps(OUT,indent=1,default=dict)); print(len(sel),{pid:len(byp[pid]) for pid in ids})
