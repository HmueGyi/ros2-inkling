#!/usr/bin/env bash
# One command for the ROS 2 package generator.
#
#   ./ros2gen.sh jazzy "Create a Python package with a talker on /chatter at 2 Hz"   generate, build and check
#   ./ros2gen.sh run jazzy [executable]      launch a node from the latest successful package for that distro
#   ./ros2gen.sh files jazzy                 show the files of that package
#   ./ros2gen.sh search humble "nav2 costmap plugin"                                 show matching references
#   ./ros2gen.sh server [ros2|base] | stop | status   start (fine-tuned ros2 model by default), stop or check the server
#   ROS2GEN_BACKEND=external ROS2GEN_API=http://localhost:8081/v1 ./ros2gen.sh jazzy "..." use an existing server
#
# Distros: humble, jazzy, kilted, lyrical. Extra options after the request go to ros2gen.py (--no-rag, --fix 5).
set -euo pipefail
cd "$(dirname "$0")"
API="${ROS2GEN_API:-http://localhost:8000/v1}"
BACKEND="${ROS2GEN_BACKEND:-vllm}"
WS="${ROS2GEN_WS:-$HOME/ros2gen_ws}"
VARIANT="${VARIANT:-}"
if [ "${1:-}" = server ] && [ -n "${2:-}" ]; then VARIANT="$2"; fi
if [ -z "$VARIANT" ]; then [ -d "$HOME/inkling-ft/model-ros2" ] && VARIANT=ros2 || VARIANT=base; fi
case "$VARIANT" in
  ros2) MODEL_DIR="${MODEL_DIR:-$HOME/inkling-ft/model-ros2}"; SERVED="inkling-ros2" ;;   # fine-tuned on ROS 2
  base) MODEL_DIR="${MODEL_DIR:-$HOME/inkling-ft/model}";      SERVED="thinkingmachines/Inkling-2-Mini" ;;
  *) echo "unknown model '$VARIANT' (use: ros2 or base)"; exit 1 ;;
esac
GPU_FRACTION="${GPU_FRACTION:-0.35}"      # share of GPU memory for the model server
MAX_LEN="${MAX_LEN:-65536}"

case "$BACKEND" in
  vllm|external) ;;
  *) echo "unknown backend '$BACKEND' (use: vllm or external)" >&2; exit 1 ;;
esac

api_models() {
  if [ -n "${ROS2GEN_API_KEY:-}" ]; then
    curl -s -m 5 -H "Authorization: Bearer $ROS2GEN_API_KEY" "$API/models" 2>/dev/null
  else
    curl -s -m 5 "$API/models" 2>/dev/null
  fi
}

server_up() { api_models | grep -q '"id"'; }

ensure_model_server() {
  if [ "$BACKEND" = vllm ]; then
    start_server
  elif ! server_up; then
    echo "[server] no external model server at $API; start llama.cpp or set ROS2GEN_API to its /v1 endpoint" >&2
    exit 1
  else
    echo "[server] using external model server at $API"
  fi
}

start_server() {
  if server_up; then echo "[server] already running at $API"; return; fi
  if docker ps -q -f name='^inkling$' | grep -q .; then
    echo "[server] the 'inkling' container is still starting; waiting for it ..."
  elif docker ps -q -f publish=8000 | grep -q .; then
    echo "[server] port 8000 is used by another container, which is not answering as a model server:"
    docker ps -f publish=8000 --format '  {{.Names}} ({{.Status}})'; exit 1
  else
    echo "[server] starting vLLM with the $VARIANT model ($SERVED, about 5 minutes) ..."
    docker rm -f inkling >/dev/null 2>&1 || true
    docker run -d --name inkling --restart unless-stopped --gpus all --ipc=host -p 8000:8000 \
    -e HF_HUB_OFFLINE=1 -v "$MODEL_DIR:/model" \
    vllm/vllm-openai:nightly /model \
    --served-model-name "$SERVED" \
    --tensor-parallel-size 1 --reasoning-parser inkling \
    --gpu-memory-utilization "$GPU_FRACTION" --max-model-len "$MAX_LEN" \
    --enable-auto-tool-choice --tool-call-parser inkling \
    --speculative-config '{"method":"dspark","num_speculative_tokens":7,"draft_sample_method":"probabilistic"}' >/dev/null
  fi
  for _ in $(seq 1 90); do
    server_up && { echo "[server] ready"; return; }
    docker ps -q -f name='^inkling$' | grep -q . || { echo "[server] failed to start:"; docker logs --tail 20 inkling; exit 1; }
    sleep 10
  done
  echo "[server] not ready after 15 minutes; see: docker logs inkling"; exit 1
}

latest() {   # prints "run package exe1 exe2 ..." for the newest successful result of a distro
  python3 - "$WS/$1" <<'EOF'
import glob, json, os, sys
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*", "result.json")), reverse=True):
    r = json.load(open(f))
    if r.get("success"):
        print(r["run"], r["package"], *r.get("executables", []))
        break
EOF
}

case "${1:-}" in
  server) ensure_model_server ;;
  stop)
    if [ "$BACKEND" = external ]; then
      echo "[server] external server is not managed here; stop it on its host"
    else
      docker rm -f inkling >/dev/null 2>&1 && echo "[server] stopped" || echo "[server] was not running under the name 'inkling'"
    fi ;;
  status)
    server_up && echo "[server] running at $API, model: $(api_models | python3 -c 'import json,sys;print(", ".join(m["id"] for m in json.load(sys.stdin)["data"]))')" || echo "[server] not running"
    docker ps --format '{{.Names}}  {{.Status}}' | grep -E '^(inkling|ros2gen-)' || true ;;
  search) python3 ros2gen.py search --distro "$2" "$3" ;;
  files)
    read -r run pkg _ <<<"$(latest "$2")"
    [ -n "${run:-}" ] || { echo "no successful package for $2 yet"; exit 1; }
    echo "$WS/$2/$run/src/$pkg"; (cd "$WS/$2/$run/src/$pkg" && find . -type f | sort) ;;
  run)
    read -r run pkg exes <<<"$(latest "$2")"
    [ -n "${run:-}" ] || { echo "no successful package for $2 yet"; exit 1; }
    exe="${3:-${exes%% *}}"
    [ -n "$exe" ] || { echo "package $pkg has no executables"; exit 1; }
    echo "[run] ros2 run $pkg $exe   (package from $run, other executables: ${exes:-none}; Ctrl+C to stop)"
    docker exec -it "ros2gen-$2" bash -c "source /ws/$run/install/setup.bash && ros2 run $pkg $exe" ;;
  humble|jazzy|kilted|lyrical)
    [ -n "${2:-}" ] || { echo "usage: $0 <distro> \"request\""; exit 1; }
    distro="$1"; request="$2"; shift 2
    ensure_model_server
    python3 ros2gen.py gen --distro "$distro" "$request" "$@" ;;
  *) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
