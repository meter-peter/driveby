import json,glob,os,hashlib,collections,sys
B=sys.argv[1]
def load(d):
    p=os.path.join(d,'validation-report-latest.json')
    if not os.path.exists(p): return None
    r=json.load(open(p))
    return {x['Principle']['ID'] if 'ID' in x['Principle'] else x['Principle']['id']:x for x in r['principles']}
def summ(res):
    if res is None: return 'NO REPORT'
    return ' '.join(f"{k}:{'P' if v['Passed'] else 'F'}" for k,v in sorted(res.items()))
def h(res):
    if res is None: return None
    return hashlib.md5(json.dumps({k:{kk:vv for kk,vv in v.items()} for k,v in res.items()},sort_keys=True,default=str).encode()).hexdigest()[:6]
out=[]
for grp in ('controlled','suite','feedback'):
    for d in sorted(glob.glob(f'{B}/{grp}/*')):
        n=os.path.basename(d); row={}
        for b in ('old','new'):
            runs=sorted(glob.glob(f'{d}/{b}*'))
            rs=[load(x) for x in runs]
            row[b]=(summ(rs[0]), len({h(x) for x in rs}))
        chg='' if row['old'][0]==row['new'][0] else '  <-- CHANGED'
        print(f"{grp}/{n}\n   old {row['old'][0]} (distinct reports over runs: {row['old'][1]})\n   new {row['new'][0]} (distinct: {row['new'][1]}){chg}")
