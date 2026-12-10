#!/bin/bash
# sequential: one nested claude at a time; need >= 8 GB available
cd /home/meter-peter/development/driveby
R=results/revision-2026-12/repair
python3 - <<'P' > /tmp/claude-1000/s/284928899749/scratchpad/trials.txt
import json
for n,p in json.load(open("results/revision-2026-12/repair/trial-specs.json")):
    for c in ("C0","C1","C2"): print(n,p,c)
P
while read n p c; do
  [ -f $R/trials/$n-$c/result.json ] && continue
  while [ $(free -m | awk '/Mem:/{print $7}') -lt 8192 ]; do echo "waiting mem"; sleep 20; done
  free -h | sed -n 2p >> $R/trial-free.log
  python3 tools/revision/repair-run/run_trial.py $n $p $c >> $R/trials.log 2>&1
done < /tmp/claude-1000/s/284928899749/scratchpad/trials.txt
touch $R/trials.done
