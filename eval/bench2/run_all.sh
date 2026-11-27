#!/usr/bin/env bash
# Both models, one after the other, once the earlier comparison and speed test have finished.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; cd ~/ros2_rag
until grep -q "SPEED DONE" ~/compare/speed.log 2>/dev/null; do pgrep -f "[s]peed_compare.sh|[r]un_compare.sh" >/dev/null || break; sleep 60; done
./ros2gen.sh status | grep -q "inkling-ros2" || { ./ros2gen.sh stop; ./ros2gen.sh server ros2; }
"$HERE/run.sh" finetuned > "$HERE/results/finetuned.log" 2>&1
./ros2gen.sh stop; ./ros2gen.sh server base
"$HERE/run.sh" base > "$HERE/results/base.log" 2>&1
./ros2gen.sh stop; ./ros2gen.sh server ros2
echo "BENCH2 DONE" >> "$HERE/results/done.flag"
