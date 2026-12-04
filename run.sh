#!/usr/bin/env bash
# Open the calm Tkinter launcher for the Inkling ROS 2 workspaces.
# Usage: ./run.sh [humble|jazzy] [workspace-name]
# Start llama-server on mr_robot first. See app/README.md for setup details.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  cat <<'HELP'
Open the Inkling Tkinter launcher. It does not open a VS Code window.

Usage:
  ./run.sh [humble|jazzy] [workspace-name]

Examples:
  ./run.sh humble
  ./run.sh jazzy my_jazzy_robot

The window checks llama-server and provides Humble/Jazzy workspace buttons.
Start llama-server on mr_robot first. See app/README.md for details.
HELP
  exit 0
fi

DISTRO="${1:-humble}"
shift || true

cd "$REPO_ROOT"
export ROS2GEN_API="${ROS2GEN_API:-http://192.168.1.34:8081/v1}"
exec "$REPO_ROOT/app/run.sh" "$DISTRO" "$@"
