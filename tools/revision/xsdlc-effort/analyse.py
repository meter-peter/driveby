#!/usr/bin/env python3 -I
import yaml,sys,json,difflib,collections,os
D=sys.argv[1]
def load(p): 
    txt=open(p).read(); return txt,[d for d in yaml.safe_load_all(txt) if d]
def system(d):
    k=d['kind']; g=d['apiVersion'].split('/')[0]
    if k=='Object':
        m=d['spec']['forProvider']['manifest']; k=m['kind']; g=m['apiVersion'].split('/')[0]
    if g=='repo.github.upbound.io': return 'GitHub'
    if g=='promoter.argoproj.io': return 'GitOps Promoter'
    if k=='Application': return 'Argo CD'
    if k in('EventBus','EventSource','Sensor'): return 'Argo Events'
    if k=='WorkflowTemplate': return 'Argo Workflows'
    return 'Kubernetes core (Secret/Service/Ingress/RBAC/SA)'
def stats(path):
    txt,docs=load(path); res=[d for d in docs if d['kind']!='XSDLC']
    kinds=collections.Counter(); inner=collections.Counter(); sysc=collections.Counter()
    for d in res:
        kinds[d['kind']]+=1
        ik=d['spec']['forProvider']['manifest']['kind'] if d['kind']=='Object' else d['kind']
        inner[ik]+=1; sysc[system(d)]+=1
    # lines/bytes of resource docs only
    parts=[]; 
    for blk in txt.split('\n---\n'):
        if 'kind: XSDLC' in blk.split('\n')[1:3] or blk.lstrip('-\n ').startswith('apiVersion: driveby.io') : continue
        parts.append(blk)
    body='\n---\n'.join(parts)
    return dict(objects=len(res),wrapper_kinds=dict(kinds),effective_kinds=dict(inner),systems=dict(sysc),lines=body.count('\n')+1,bytes=len(body.encode()),docs=res)
out={}
S={}
for E in (2,3,4): S[E]=stats(f'{D}/xrs/rendered-xr-E{E}.yaml')
S3=S[3]
b3=stats(f'{D}/rendered-perfect-api-3env.yaml')
out['one_xsdlc_3env']={k:v for k,v in b3.items() if k!='docs'}
xrf=lambda f: open(f'{D}/xrs/{f}').read()
out['xr_claim']={E:dict(lines=xrf(f'xr-E{E}.yaml').count('\n'),bytes=len(xrf(f'xr-E{E}.yaml').encode())) for E in (2,3,4)}
out['original_example_claim']=dict(lines=open(f'{D}/xr-perfect-api-3env.yaml').read().count('\n'),bytes=len(open(f'{D}/xr-perfect-api-3env.yaml').read().encode()))
out['per_E']={E:{k:v for k,v in S[E].items() if k!='docs'} for E in S}
sc={}
for N in (1,5,10,20):
    for E in (2,3,4):
        sc[f'N{N}_E{E}']=dict(xsdlc_claim_lines=N*out['xr_claim'][E]['lines'],xsdlc_claim_files=N,rendered_objects=N*S[E]['objects'],rendered_lines=N*S[E]['lines'],rendered_bytes=N*S[E]['bytes'],ratio_lines=round(S[E]['lines']/out['xr_claim'][E]['lines'],1))
out['scaling']=sc
def ldiff(a,b):
    A=open(a).read().splitlines(); B=open(b).read().splitlines()
    add=rem=0
    for l in difflib.unified_diff(A,B,lineterm='',n=0):
        if l.startswith('+') and not l.startswith('+++'): add+=1
        if l.startswith('-') and not l.startswith('---'): rem+=1
    return add,rem
def objdiff(sa,sb):
    ka={d['metadata']['name']:yaml.dump(d) for d in sa['docs']}; kb={d['metadata']['name']:yaml.dump(d) for d in sb['docs']}
    new=[n for n in kb if n not in ka]; gone=[n for n in ka if n not in kb]; chg=[n for n in kb if n in ka and ka[n]!=kb[n]]
    return dict(new=len(new),removed=len(gone),modified=len(chg))
m={}
def scen(name,xa,xb,ra,rb,sa,sb):
    xa_,xr_=ldiff(f'{D}/xrs/{xa}',f'{D}/xrs/{xb}'); ma,mr=ldiff(f'{D}/xrs/{ra}',f'{D}/xrs/{rb}')
    m[name]=dict(xsdlc_lines_added=xa_,xsdlc_lines_removed=xr_,xsdlc_files=1,manual_lines_added=ma,manual_lines_removed=mr,manual_objects=objdiff(sa,sb))
S_p=stats(f'{D}/xrs/rendered-xr-E3-p95-500ms.yaml'); S_r=stats(f'{D}/xrs/rendered-xr-E3-renamed.yaml')
scen('add_env_3_to_4','xr-E3.yaml','xr-E4.yaml','rendered-xr-E3.yaml','rendered-xr-E4.yaml',S[3],S[4])
scen('change_P95_2s_to_500ms','xr-E3.yaml','xr-E3-p95-500ms.yaml','rendered-xr-E3.yaml','rendered-xr-E3-p95-500ms.yaml',S[3],S_p)
scen('rename_api_perfect-api_to_orders-api','xr-E3.yaml','xr-E3-renamed.yaml','rendered-xr-E3.yaml','rendered-xr-E3-renamed.yaml',S[3],S_r)
out['maintenance']=m
json.dump(out,open(f'{D}/effort.json','w'),indent=1)
print(json.dumps(out,indent=1))
