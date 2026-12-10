#!/usr/bin/env bash
# Repeatability of static validation, old vs new binary: 30 small/medium corpus
# specs (first 30 by sample order that validated earlier and are < 400 kB) x 10 runs.
set -u
D=/home/meter-peter/development/driveby; C=$D/results/revision-2026-12/corpus
OUT=$D/results/revision-2026-12/static-v2/repeat; mkdir -p $OUT
python3 -I - "$C" > $OUT/specs.txt <<'PY'
import csv,os,sys
C=sys.argv[1]; n=0
for r in csv.DictReader(open(os.path.join(C,'sample.csv'))):
    f=os.path.join(C,r['file']); i=os.path.basename(f).rsplit('.',1)[0]
    if os.path.getsize(f)<400_000 and os.path.exists(os.path.join(C,'reports',i,'validation-report-latest.json')):
        print(f); n+=1
    if n==30: break
PY
for bin in driveby driveby-v2; do
  while read -r f; do
    id=$(basename "$f"); id=${id%.*}
    for i in $(seq 1 10); do
      o=$OUT/$bin/$id/$i; rm -rf $o; mkdir -p $o
      systemd-run --user --scope -q -p MemoryMax=2500M -p MemorySwapMax=0 timeout 120 $D/driveby-cli/$bin validate-only --openapi "$f" \
        --host example.org --protocol https --port 443 --validation-mode strict --report-dir $o >/dev/null 2>&1
    done
  done < $OUT/specs.txt
done
echo DONE > $OUT/done
