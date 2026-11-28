#!/usr/bin/env bash
# Same as run.sh, but the agent is Claude Code pointed at the local vLLM server (as ros2claude does):
# no Anthropic account or usage. Results in results/<label>/results.tsv.
#   ./run_claude.sh <label> [first_task_number]
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; LABEL="$1"; FROM="${2:-1}"
DSH="$HOME/harness_pkgs/ros2-specialist"; CLAUDE="${CLAUDE:-$(command -v claude || echo "$HOME/.local/bin/claude")}"
BASE="http://localhost:8000"
MODEL="$(curl -s -m 5 $BASE/v1/models | python3 -c 'import json,sys;print(json.load(sys.stdin)["data"][0]["id"])')" || { echo "no model server"; exit 1; }
CTX="$(curl -s -m 5 $BASE/v1/models | python3 -c 'import json,sys;print(json.load(sys.stdin)["data"][0].get("max_model_len") or 65536)')"
export ANTHROPIC_BASE_URL="$BASE" ANTHROPIC_API_KEY=local ANTHROPIC_AUTH_TOKEN=local
export ANTHROPIC_MODEL="$MODEL" ANTHROPIC_SMALL_FAST_MODEL="$MODEL"
export ANTHROPIC_DEFAULT_OPUS_MODEL="$MODEL" ANTHROPIC_DEFAULT_SONNET_MODEL="$MODEL" ANTHROPIC_DEFAULT_HAIKU_MODEL="$MODEL"
export CLAUDE_CODE_MAX_CONTEXT_TOKENS="$CTX" CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 DISABLE_TELEMETRY=1 DISABLE_AUTOUPDATER=1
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
  printf '@AGENTS.md\n' > CLAUDE.md
  echo "===== $id [$distro] claude-code/$MODEL: ${req:0:80}"
  t0=$(date +%s)
  timeout 1800 "$CLAUDE" -p "$req" --allowedTools "Bash Read Write Edit Glob Grep" --output-format stream-json --verbose > agent.log 2>&1 < /dev/null
  t1=$(date +%s)
  checks=$(grep -o 'tools/ros2check' agent.log | wc -l)
  g=$("$HERE/grade.sh" "$ws" "$id" 2>&1 < /dev/null); first=$(echo "$g" | head -1)
  echo "      $first  ($((t1-t0)) s, ~$checks build-check mentions)"; echo "$g" | sed -n '2,4p' | sed 's/^/        /'
  b=$(echo "$first" | sed -n 's/.*build=\([^ ]*\).*/\1/p'); s=$(echo "$first" | sed -n 's/.*start=\([^ ]*\).*/\1/p'); f=$(echo "$first" | sed -n 's/.*behaviour=\([^ ]*\).*/\1/p')
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$distro" "claude-code/$MODEL" "$b" "$s" "$f" "$((t1-t0))" "$checks" >> "$OUT/results.tsv"
done < "$HERE/tasks.jsonl"
python3 - "$OUT/results.tsv" <<'PY'
import csv, sys
r = list(csv.DictReader(open(sys.argv[1]), delimiter="\t")); n = len(r)
b = sum(x["build"] == "ok" for x in r); s = sum(x["start"] == "ok" for x in r); f = sum(x["behaviour"] == "PASS" for x in r)
print(f"===== {r[0]['model'] if r else '?'}: build {b}/{n}, start {s}/{n}, behaviour {f}/{n}; "
      f"median {sorted(int(x['seconds']) for x in r)[n // 2] if n else 0} s per task")
PY
