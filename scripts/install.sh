#!/usr/bin/env bash
# Install the generator and the agent tools on this machine, or on another one over SSH:
#   ./scripts/install.sh                 this machine
#   ./scripts/install.sh user@host       a remote machine (needs rsync and ssh access)
# Puts: ~/ros2_rag (ros2gen), ~/harness_pkgs/ros2-specialist (agent workspace kit), and
# ros2agent / ros2claude in ~/.local/bin. Needs rag/corpus.jsonl (scripts/build_data.sh).
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; HOST="${1:-}"
[ -f "$R/rag/corpus.jsonl" ] || { echo "rag/corpus.jsonl missing: run scripts/build_data.sh first"; exit 1; }
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
cp -R "$R/rag" "$STAGE/ros2_rag"
mkdir -p "$STAGE/harness_pkgs"
cp -R "$R/agent/ros2-specialist" "$STAGE/harness_pkgs/ros2-specialist"
cp "$R/rag/ros2gen.py" "$R/rag/corpus.jsonl" "$STAGE/harness_pkgs/ros2-specialist/toolchain/"
for v in claude codex; do                                   # optional OpenHarness variants: shared files, own manifest
  d="$STAGE/harness_pkgs/ros2-specialist-$v"; mkdir -p "$d"; cp "$R/agent/ros2-specialist-$v/harness.json" "$d/"
  for f in AGENTS.md toolchain bin; do ln -s ../ros2-specialist/$f "$d/$f"; done
  cp -R "$R/agent/ros2-specialist/template" "$R/agent/ros2-specialist/skills" "$d/"; rm -f "$d/template/opencode.json"
done
cp "$R/eval/agent_bench.sh" "$STAGE/harness_pkgs/"
find "$STAGE" -name __pycache__ -prune -exec rm -rf {} +
LINKS='mkdir -p ~/.local/bin && ln -sf ~/harness_pkgs/ros2-specialist/bin/ros2agent ~/.local/bin/ros2agent && ln -sf ~/harness_pkgs/ros2-specialist/bin/ros2claude ~/.local/bin/ros2claude && (sh ~/harness_pkgs/ros2-specialist/toolchain/doctor.sh || true)'
if [ -z "$HOST" ]; then
  rsync -a "$STAGE/ros2_rag/" ~/ros2_rag/ && rsync -a "$STAGE/harness_pkgs/" ~/harness_pkgs/ && bash -c "$LINKS"
else
  rsync -a "$STAGE/ros2_rag/" "$HOST:ros2_rag/" && rsync -a "$STAGE/harness_pkgs/" "$HOST:harness_pkgs/" && ssh "$HOST" "$LINKS"
fi
echo "installed. Start the model server with ~/ros2_rag/ros2gen.sh server, then: ros2agent new my_robot jazzy"
