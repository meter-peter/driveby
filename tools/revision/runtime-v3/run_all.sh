#!/usr/bin/env bash
# Runtime re-run with DriveBy 26c9d8c (P007 success counting, P006 auth probe gating), sequential.
set -u; cd "$(dirname "$0")"; mkdir -p /tmp/rt
OUT=/home/meter-peter/development/driveby/results/revision-2026-12/runtime-v3; mkdir -p $OUT
sha256sum ../../../driveby-cli/driveby-v2 > $OUT/binary.sha256; git -C ../../.. rev-parse HEAD > $OUT/commit.txt
python3 exp1_v2.py > $OUT/task1.log 2>&1
python3 exp3_v2.py p006 > $OUT/p006.log 2>&1
python3 exp3_v2.py p007 > $OUT/p007.log 2>&1
EXTRA_DELAYS="197 198" python3 exp4_v2.py > $OUT/sweep.log 2>&1
python3 exp2_v2.py > $OUT/task2.log 2>&1
python3 exp_g4_v2.py > $OUT/g4.log 2>&1
python3 analyze1_v2.py > $OUT/analyze1.log 2>&1; python3 analyze3_v2.py > $OUT/analyze3.log 2>&1
echo DONE > $OUT/done
