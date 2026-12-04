#!/usr/bin/env bash
# Open the ROS 2 Humble workspace and connect OpenCode to mr_robot's llama.cpp.
# Usage: ./run.sh [humble|jazzy] [workspace-name]
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DISTRO="${1:-humble}"
shift || true

cd "$REPO_ROOT"
export ROS2GEN_API="${ROS2GEN_API:-http://192.168.1.34:8081/v1}"
exec "$REPO_ROOT/app/run.sh" "$DISTRO" "$@"
