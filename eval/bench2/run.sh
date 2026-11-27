#!/usr/bin/env bash
# Run the OpenCode agent on every bench2 task with the model the vLLM server is serving, then grade each
# workspace (build, start, hidden behaviour check). The agent never sees the checks.
#   ./run.sh <label> [first_task_number]       results in results/<label>/results.tsv
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; LABEL="$1"; FROM="${2:-1}"
DSH="$HOME/harness_pkgs/ros2-specialist"; OPENCODE="${OPENCODE:-$HOME/.opencode/bin/opencode}"
MODEL="$(curl -s -m 5 localhost:8000/v1/models | python3 -c 'import json,sys;print(json.load(sys.stdin)["data"][0]["id"])')" || { echo "no model server"; exit 1; }
OUT="$HERE/results/$LABEL"; mkdir -p "$OUT"; [ "$FROM" -gt 1 ] || printf 'id\tdistro\tmodel\tbuild\tstart\tbehaviour\tseconds\tchecks\n' > "$OUT/results.tsv"
n=0
while IFS= read -r line; do
  n=$((n+1)); [ "$n" -lt "$FROM" ] && continue
  id=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1])["id"])' "$line")
  distro=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1])["distro"])' "$line")
  req=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1])["request"])' "$line")
  ws="$OUT/$id"; rm -rf "$ws"; mkdir -p "$ws"; cd "$ws"
  cp -r "$DSH/template/." . && HARNESS_DSH_DIR="$DSH" sh "$DSH/toolchain/init-workspace.sh"
  printf '{\n  "distro": "%s"\n}\n' "$distro" > ros2.json
  python3 - "$MODEL" <<'PY'
import json, sys
c = json.load(open("opencode.json")); m = sys.argv[1]
c["provider"]["vllm"]["models"].setdefault(m, {"name": m, "limit": {"context": 65536, "output": 8192}})
c["model"] = "vllm/" + m; json.dump(c, open("opencode.json", "w"), indent=2)
PY
  echo "===== $id [$distro] $MODEL: ${req:0:80}"
  t0=$(date +%s); timeout 1800 "$OPENCODE" run "$req" > agent.log 2>&1 < /dev/null; t1=$(date +%s)
  checks=$(grep -c "tools/ros2check" agent.log)
  g=$("$HERE/grade.sh" "$ws" "$id" 2>&1 < /dev/null); first=$(echo "$g" | head -1)
  echo "      $first  ($((t1-t0)) s, $checks build checks)"; echo "$g" | sed -n '2,4p' | sed 's/^/        /'
  b=$(echo "$first" | sed -n 's/.*build=\([^ ]*\).*/\1/p'); s=$(echo "$first" | sed -n 's/.*start=\([^ ]*\).*/\1/p'); f=$(echo "$first" | sed -n 's/.*behaviour=\([^ ]*\).*/\1/p')
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$distro" "$MODEL" "$b" "$s" "$f" "$((t1-t0))" "$checks" >> "$OUT/results.tsv"
done < "$HERE/tasks.jsonl"
python3 - "$OUT/results.tsv" <<'PY'
import csv, sys
r = list(csv.DictReader(open(sys.argv[1]), delimiter="\t")); n = len(r)
b = sum(x["build"] == "ok" for x in r); s = sum(x["start"] == "ok" for x in r); f = sum(x["behaviour"] == "PASS" for x in r)
print(f"===== {r[0]['model'] if r else '?'}: build {b}/{n}, start {s}/{n}, behaviour {f}/{n}; "
      f"median {sorted(int(x['seconds']) for x in r)[n // 2] if n else 0} s per task")
PY
