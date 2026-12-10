#!/usr/bin/env bash
# run_strict.sh SAMPLE_CSV(with 'file' and 'group' cols, relative to BASE) BASE REPORTS_DIR
# Runs `driveby validate-only --validation-mode strict` on every spec file (local copy).
set -u
CSV="$1"; BASE="$2"; OUT="$3"
BIN="${DRIVEBY_BIN:-/home/meter-peter/development/driveby/driveby-cli/driveby}"
mkdir -p "$OUT"
python3 -I - "$CSV" <<'PY' | while IFS=$'\t' read -r file; do
import csv,sys
for r in csv.DictReader(open(sys.argv[1])): print(r["file"])
PY
  id="$(basename "$file" .json)"
  mkdir -p "$OUT/$id"
  "$BIN" validate-only --openapi "$BASE/$file" --host example.org --protocol https --port 443 \
     --validation-mode strict --report-dir "$OUT/$id" >"$OUT/$id/stdout.log" 2>"$OUT/$id/stderr.log"
  echo "$id $?" >> "$OUT/exit-codes.txt"
done
