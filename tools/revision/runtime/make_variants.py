#!/usr/bin/env python3
"""Generate API variants from apis/perfect-api (spec byte-identical unless noted).
Handlers are untouched except where stated; response faults are injected by an
ASGI-level middleware appended to the module."""
import os, shutil, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
BASE = os.path.join(ROOT, "apis/perfect-api")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "variants")
src = open(os.path.join(BASE, "perfect-api.py")).read()

MW = '''
# ---- injected by tools/revision/runtime/make_variants.py ----
import asyncio as _asyncio, os as _os, json as _json
from starlette.responses import Response as _Response
FAULT = "%(fault)s"
DELAY_MS = int(_os.environ.get("DELAY_MS", "%(delay)s"))

def _mutate(fault, data, path, method):
    if fault in ("a_wrong_type", "b_missing_field", "f_value_drift"):
        items = data if isinstance(data, list) else [data]
        for it in items:
            if not isinstance(it, dict):
                continue
            if fault == "a_wrong_type":
                it["price"] = str(it["price"])
            elif fault == "b_missing_field":
                it.pop("id", None); it.pop("created_at", None)
            elif fault == "f_value_drift":
                it["name"] = it["name"][::-1]; it["in_stock"] = not it["in_stock"]
    return data

@app.middleware("http")
async def _fault_mw(request, call_next):
    if DELAY_MS:
        await _asyncio.sleep(DELAY_MS / 1000.0)
    resp = await call_next(request)
    p, m = request.url.path, request.method
    targets = {("/products", "GET", 200), ("/products", "POST", 201)}
    hit = (p, m, resp.status_code) in targets or (FAULT in ("a2_wrong_type_by_id", "b2_missing_by_id") and p.startswith("/products/") and m == "GET" and resp.status_code == 200)
    if FAULT in ("a2_wrong_type_by_id", "b2_missing_by_id"):
        hit = hit and p.startswith("/products/")
    if FAULT and hit and FAULT not in ("c_auth_bypass", "d_auth_500", "g_empty_store", "h_seeded"):
        body = b"".join([c async for c in resp.body_iterator])
        headers = {k: v for k, v in resp.headers.items() if k.lower() not in ("content-length", "content-type")}
        ctype = resp.headers.get("content-type", "application/json")
        if FAULT == "e_content_type":
            ctype = "text/plain; charset=utf-8"
        else:
            body = _json.dumps(_mutate({"a2_wrong_type_by_id": "a_wrong_type", "b2_missing_by_id": "b_missing_field"}.get(FAULT, FAULT), _json.loads(body), p, m)).encode()
        return _Response(content=body, status_code=resp.status_code, headers=headers, media_type=ctype)
    return resp
'''

def variant(name, fault="", delay=0, patch=None, empty=False, seed=False):
    s = src
    if patch: s = patch(s)
    if empty:
        # store starts empty: drop the seeded products (tasks untouched)
        s = s.replace("    for product_data in example_products:", "    for product_data in []:")
    if seed:
        blk = ('    products_db["f7cfc49d-824b-4728-a4c4-45e5901e3d42"] = {"id": "f7cfc49d-824b-4728-a4c4-45e5901e3d42", "name": "Wireless Headphones", "description": "d", "price": 99.99, "category": "electronics", "in_stock": True, "tags": [], "created_at": get_current_time(), "updated_at": get_current_time()}\n')
        s = s.replace("    for product_data in example_products:", blk + "    for product_data in example_products:")
    s = s + MW % {"fault": fault, "delay": delay}
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "perfect-api.py"), "w").write(s)
    shutil.copy(os.path.join(BASE, "openapi.json"), d)

def bypass(s):  # GET /products: no auth dependency
    i = s.index("async def get_products(")
    j = s.index("_auth=Depends(verify_auth)", i)
    return s[:j] + "_auth=Depends(lambda: True)" + s[j + len("_auth=Depends(verify_auth)"):]

def auth500(s):
    old = "    raise HTTPException(\n        status_code=401,"
    assert old in s
    return s.replace(old, "    raise HTTPException(\n        status_code=500,", 1)

variant("reference")
variant("a_wrong_type", "a_wrong_type")
variant("a2_wrong_type_by_id", "a2_wrong_type_by_id")
variant("b_missing_field", "b_missing_field")
variant("c_auth_bypass", "c_auth_bypass", patch=bypass)
variant("d_auth_500", "d_auth_500", patch=auth500)
variant("e_content_type", "e_content_type")
variant("f_value_drift", "f_value_drift")
variant("g_empty_store", "g_empty_store", empty=True)
variant("delay", "", delay=0)   # DELAY_MS env at run time
variant("h_seeded", "", seed=True)
variant("h2_seeded_missing_by_id", "b2_missing_by_id", seed=True)
import json
sp = json.load(open(os.path.join(BASE, "openapi.json")))
for m in ("get", "put", "delete"):
    sp["paths"]["/products/{product_id}"][m]["responses"].pop("404")
json.dump(sp, open(os.path.join(OUT, "openapi_no404.json"), "w"), indent=2)
print("ok")
