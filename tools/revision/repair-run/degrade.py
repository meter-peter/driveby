#!/usr/bin/env python3
"""Degrade apis/perfect-api/openapi.json: strip string description/summary, example/examples, and all 4xx/5xx/default responses."""
import json, sys
src, dst = sys.argv[1:3]
s = json.load(open(src))
stats = {"descriptions": 0, "examples": 0, "error_responses": 0}
def strip(o):
    if isinstance(o, dict):
        for k in list(o):
            if k in ("description", "summary") and isinstance(o[k], str): del o[k]; stats["descriptions"] += 1
            elif k in ("example", "examples"): del o[k]; stats["examples"] += 1
            else: strip(o[k])
    elif isinstance(o, list):
        for v in o: strip(v)
for p in s["paths"].values():
    for o in p.values():
        if isinstance(o, dict) and "responses" in o:
            for c in list(o["responses"]):
                if c == "default" or c[0] in "45": del o["responses"][c]; stats["error_responses"] += 1
s["components"].pop("responses", None)
strip(s)
json.dump(s, open(dst, "w"), indent=2)
print(stats)
