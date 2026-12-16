#!/usr/bin/env bash
# Composed static gate as a CI step would run it: Spectral (spectral:oas) then Vacuum (recommended),
# fail if either reports an error-severity finding. Exit 0 = pass, 1 = fail, 2 = tool failure.
set -u
SPEC="$1"; T=/home/meter-peter/development/driveby/results/revision-2026-12/static-baseline
SP="$T/tools/node_modules/.bin/spectral"; VA="$T/tools/node_modules/@quobix/vacuum/bin/vacuum"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
"$SP" lint -q -r "$T/spectral-oas.yaml" -f json "$SPEC" > "$tmp/s.json" 2>/dev/null
"$VA" spectral-report -o -q "$SPEC" > "$tmp/v.json" 2>/dev/null
python3 -I - "$tmp/s.json" "$tmp/v.json" <<'PY'
import json, sys
n = 0
for f in sys.argv[1:]:
    t = open(f).read(); i = t.find("[")
    if i < 0: sys.exit(2)
    n += sum(1 for x in json.loads(t[i:]) if x.get("severity") == 0)
sys.exit(1 if n else 0)
PY
