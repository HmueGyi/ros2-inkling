#!/usr/bin/env bash
# Run the OpenCode agent on every task in tasks.jsonl, one fresh workspace each, and record PASS/FAIL.
# Usage: ./agent_bench.sh ~/ros2_rag/tasks.jsonl [out_dir]
set -uo pipefail
TASKS="$1"; OUT="${2:-$HOME/agent_bench}"; DSH="$HOME/harness_pkgs/ros2-specialist"
OPENCODE="${OPENCODE:-$HOME/.opencode/bin/opencode}"
mkdir -p "$OUT"; [ "${SKIP:-0}" -gt 0 ] || : > "$OUT/results.tsv"
i=0; SKIP="${SKIP:-0}"
while IFS= read -r line; do
  [ -z "$line" ] && continue
  i=$((i+1)); [ "$i" -le "$SKIP" ] && continue
  distro=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1]).get("distro","jazzy"))' "$line")
  req=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1])["request"])' "$line")
  ws="$OUT/task$i"; rm -rf "$ws"; mkdir -p "$ws"; cd "$ws"
  cp -r "$DSH/template/." . && HARNESS_DSH_DIR="$DSH" sh "$DSH/toolchain/init-workspace.sh"
  printf '{\n  "distro": "%s"\n}\n' "$distro" > ros2.json
  echo "===== task $i [$distro] ${req:0:90}"
  t0=$(date +%s)
  timeout 1800 "$OPENCODE" run "$req" > agent.log 2>&1 < /dev/null; arc=$?
  t1=$(date +%s)
  ./tools/ros2check > final_check.log 2>&1 < /dev/null; crc=$?
  verdict=$([ $crc -eq 0 ] && echo PASS || echo FAIL)
  checks=$(grep -c "tools/ros2check" agent.log)
  echo "      $verdict  agent exit $arc, $((t1-t0)) s, ros2check called $checks times; $(head -1 final_check.log | cut -c1-120)"
  printf '%s\t%s\t%s\t%s\t%s\n' "$i" "$distro" "$verdict" "$((t1-t0))" "$checks" >> "$OUT/results.tsv"
done < "$TASKS"
pass=$(grep -c PASS "$OUT/results.tsv")
echo "===== agent: $pass/$i packages build and start (independent re-check after the agent finished). Workspaces in $OUT"
