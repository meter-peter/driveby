#!/usr/bin/env python3 -I
# Generate XSDLC claims for scaling/maintenance. usage: make_xrs.py OUTDIR
import sys,os
out=sys.argv[1]; os.makedirs(out,exist_ok=True)
def envs(E, p95="2s"):
    s=["    - name: dev\n"]
    if E>=3: s.append("    - name: staging\n      gate:\n        checks:\n          - type: validate-only\n            validationConfig:\n              validationMode: test-ready\n          - type: functional-test\n")
    if E>=4: s.append("    - name: preprod\n      gate:\n        checks:\n          - type: validate-only\n            validationConfig:\n              validationMode: test-ready\n          - type: functional-test\n")
    s.append(f"    - name: prod\n      autoMerge: false\n      gate:\n        checks:\n          - type: load-test\n            loadTestConfig:\n              concurrentUsers: 10\n              testDuration: \"15s\"\n              maxLatencyP95: \"{p95}\"\n              minSuccessRate: 0.5\n")
    return "".join(s)
def xr(name,E,p95="2s",repo=None):
    repo=repo or name+"-gitops"
    return f"""apiVersion: driveby.io/v1alpha1
kind: XSDLC
metadata:
  name: {name}
  namespace: driveby
spec:
  gitopsRepository:
    owner: novelcore
    name: {repo}
  apiConfig:
    port: 8000
    openapiEndpoint: /openapi.json
  validationDefaults:
    validationMode: strict
  environments:
{envs(E,p95)}"""
for E in (2,3,4): open(f"{out}/xr-E{E}.yaml","w").write(xr("perfect-api",E))
open(f"{out}/xr-E3-p95-500ms.yaml","w").write(xr("perfect-api",3,"500ms"))
open(f"{out}/xr-E3-renamed.yaml","w").write(xr("orders-api",3))
