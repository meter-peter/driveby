#!/usr/bin/env bash
# Re-run strict validation with old and new DriveBy binaries on the controlled
# inputs, and with the new binary on the corpus. Sequential, memory-capped.
set -u
D=/home/meter-peter/development/driveby
OUT=$D/results/revision-2026-12/static-v2
OLD=$D/driveby-cli/driveby; NEW=$D/driveby-cli/driveby-v2
mkdir -p $OUT
run() { # bin label spec outdir
  local bin=$1 spec=$2 out=$3
  rm -rf "$out"; mkdir -p "$out"
  systemd-run --user --scope -q -p MemoryMax=2500M -p MemorySwapMax=0 \
    timeout 120 "$bin" validate-only --openapi "$spec" --host example.org --protocol https --port 443 \
    --validation-mode strict --report-dir "$out" >"$out/stdout.log" 2>"$out/stderr.log"
  echo "$?" > "$out/exit"
}
# controlled: mutations, combos, suite, petstore before/after; old and new, 3 reps each
for d in $D/results/per-check-injection/*/; do
  n=$(basename $d); [ -f $d/openapi.json ] || continue
  for b in old new; do for r in 1 2 3; do run $([ $b = old ] && echo $OLD || echo $NEW) $d/openapi.json $OUT/controlled/$n/$b-$r; done; done
done
for a in bad-docs no-auth broken slow perfect; do
  for b in old new; do for r in 1 2 3; do run $([ $b = old ] && echo $OLD || echo $NEW) $D/apis/$a-api/openapi.json $OUT/suite/$a/$b-$r; done; done
done
for n in petstore-baseline petstore-revised; do
  for b in old new; do run $([ $b = old ] && echo $OLD || echo $NEW) $D/results/sdt-feedback/$n/openapi.json $OUT/feedback/$n/$b; done
done
echo CONTROLLED_DONE > $OUT/progress
# corpus with the new binary
C=$D/results/revision-2026-12/corpus
python3 -I -c 'import csv,sys
for r in csv.DictReader(open(sys.argv[1])): print(r["file"])' $C/sample.csv | while read -r file; do
  id=$(basename "$file" .json); id=${id%.yaml}
  [ -f "$OUT/corpus/$id/exit" ] && continue
  run $NEW "$C/$file" "$OUT/corpus/$id"
done
echo ALL_DONE > $OUT/progress
