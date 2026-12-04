#!/usr/bin/env bash
# Open the Tkinter launcher; workspace actions run only after a button is pressed.
# Usage: app/run.sh [humble|jazzy] [workspace-name]
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DISTRO="${1:-humble}"
WORKSPACE_NAME="${2:-}"

case "$DISTRO" in humble|jazzy) ;; *) echo "Usage: $0 [humble|jazzy] [workspace-name]" >&2; exit 2 ;; esac
python3 - <<'PY'
try:
    import tkinter
except ImportError as error:
    raise SystemExit(f"Tkinter is required. Install it with: sudo apt install python3-tk ({error})")
PY

exec python3 "$APP_DIR/launcher.py" "$DISTRO" "$WORKSPACE_NAME"
