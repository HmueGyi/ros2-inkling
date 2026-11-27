#!/usr/bin/env bash
# Grade one workspace on one task after the agent has finished: build + start (ros2check), then the hidden
# behaviour check in the same container. Prints "build=.. start=.. behaviour=.." and the check's last lines.
#   grade.sh <workspace> <task_id>
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; WS="$1"; ID="$2"
cd "$WS" || exit 2
rm -rf .bench && mkdir -p .bench
cp "$HERE/bench_get.py" "$HERE/bench_pub.py" .bench/
cat "$HERE/lib.sh" "$HERE/checks/$ID.sh" > .bench/check.sh
./tools/ros2check > .bench/ros2check.log 2>&1; rc=$?
if [ $rc -ne 0 ]; then
  if grep -qE "FAIL at build|no package found" .bench/ros2check.log; then echo "build=FAIL start=- behaviour=-"; else echo "build=ok start=FAIL behaviour=-"; fi
  grep -m1 -E "^FAIL" .bench/ros2check.log | cut -c1-200; exit 1
fi
./tools/ros2exec --timeout 150 "bash /ws/.bench/check.sh" > .bench/check.log 2>&1
if grep -q "^CHECK PASS" .bench/check.log; then echo "build=ok start=ok behaviour=PASS"; exit 0; fi
echo "build=ok start=ok behaviour=FAIL"; grep -A12 "^CHECK FAIL" .bench/check.log | head -14 | cut -c1-220; exit 1
