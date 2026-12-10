#!/usr/bin/env bash
# Resumable variant: skips specs already in exit-codes.txt; 120 s timeout per spec; sequential.
set -u
CSV="$1"; BASE="$2"; OUT="$3"
BIN="${DRIVEBY_BIN:-/home/meter-peter/development/driveby/driveby-cli/driveby}"
mkdir -p "$OUT"; touch "$OUT/exit-codes.txt"
python3 -I -c '
import csv,sys
for r in csv.DictReader(open(sys.argv[1])): print(r["file"])' "$CSV" | while read -r file; do
  id="$(basename "$file" .json)"
  grep -q "^$id " "$OUT/exit-codes.txt" && continue
  rm -rf "$OUT/$id"; mkdir -p "$OUT/$id"
  ( ulimit -v 6000000; timeout 120 "$BIN" validate-only --openapi "$BASE/$file" --host example.org --protocol https --port 443 \
     --validation-mode strict --report-dir "$OUT/$id" >"$OUT/$id/stdout.log" 2>"$OUT/$id/stderr.log" )
  echo "$id $?" >> "$OUT/exit-codes.txt"
done
echo DONE >> "$OUT/exit-codes.txt"
