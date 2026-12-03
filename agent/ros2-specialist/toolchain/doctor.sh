#!/bin/sh
# Exit 0 when this machine can run the harness. One line per check.
cd "$(dirname "$0")/.."
rc=0
command -v python3 >/dev/null 2>&1 && echo "ok   python3" || { echo "miss python3"; rc=1; }
docker info >/dev/null 2>&1 && echo "ok   docker" || { echo "miss docker (not installed, not running, or no permission)"; rc=1; }
[ -f toolchain/corpus.jsonl ] && echo "ok   reference index ($(wc -l < toolchain/corpus.jsonl) documents)" || { echo "miss toolchain/corpus.jsonl"; rc=1; }
n=0
for d in humble jazzy kilted lyrical; do
  docker image inspect "ros:$d-ros-base" >/dev/null 2>&1 && { echo "ok   ros:$d-ros-base"; n=$((n+1)); } || echo "note ros:$d-ros-base not pulled yet"
done
[ "$n" -gt 0 ] || { echo "miss at least one ros:<distro>-ros-base image"; rc=1; }
if [ -n "${ROS2GEN_API_KEY:-}" ]; then
  curl -s -m 3 -H "Authorization: Bearer $ROS2GEN_API_KEY" "${ROS2GEN_API:-http://localhost:8000/v1}/models" 2>/dev/null
else
  curl -s -m 3 "${ROS2GEN_API:-http://localhost:8000/v1}/models" 2>/dev/null
fi | grep -q '"id"' && echo "ok   model server" || echo "note model server not answering at ${ROS2GEN_API:-http://localhost:8000/v1}"
exit $rc
