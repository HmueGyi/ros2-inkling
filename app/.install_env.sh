#!/usr/bin/env bash
# Prepare this laptop for ros2-inkling + OpenCode VS Code extension.
# Usage: app/.install_env.sh [humble|jazzy|both]
set -euo pipefail
export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$APP_DIR/.." && pwd)"
DISTRO_SET="${1:-both}"
EXTENSION_ID="sst-dev.opencode"
VS_CODE_HOME="${ROS2_VSCODE_HOME:-$HOME/.local/share/ros2-inkling-vscode}"

case "$DISTRO_SET" in
  humble) DISTROS=(humble) ;;
  jazzy) DISTROS=(jazzy) ;;
  both) DISTROS=(humble jazzy) ;;
  *) echo "Usage: $0 [humble|jazzy|both]" >&2; exit 2 ;;
esac

die() { echo "ERROR: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "'$1' is required. See app/README.md for dependencies."; }

need python3
need make
need git
need curl
need docker
need code

python3 - <<'PY' || die "Python 3.10 or newer is required."
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY

docker info >/dev/null 2>&1 || die "Docker is not running or this user cannot access Docker. Start Docker and check app/README.md."

opencode_bin="$(command -v opencode || true)"
opencode_version=""
if [ -n "$opencode_bin" ]; then opencode_version="$("$opencode_bin" --version 2>/dev/null || true)"; fi
home_opencode_version=""
if [ -x "$HOME/.opencode/bin/opencode" ]; then
  home_opencode_version="$("$HOME/.opencode/bin/opencode" --version 2>/dev/null || true)"
fi
if [[ ! "$opencode_version" =~ opencode\ v?2\. && ! "$home_opencode_version" =~ opencode\ v?2\. ]]; then
  echo "Installing OpenCode v2 CLI..."
  curl -fsSL https://opencode.ai/v2/install | bash
fi
export PATH="$HOME/.opencode/bin:$HOME/.local/bin:$PATH"
opencode_bin="$(command -v opencode || true)"
[ -n "$opencode_bin" ] || { [ -x "$HOME/.opencode/bin/opencode" ] && opencode_bin="$HOME/.opencode/bin/opencode"; }
[ -n "$opencode_bin" ] || die "OpenCode CLI installation failed."
opencode_version="$("$opencode_bin" --version 2>/dev/null || true)"
[[ "$opencode_version" =~ opencode\ v?2\. ]] || die "OpenCode v2 is required by the VS Code extension; found: ${opencode_version:-unknown}."

if code --list-extensions 2>/dev/null | grep -Fxq 'sst-dev.opencode-v2'; then
  echo "Removing unsupported OpenCode Beta extension..."
  code --uninstall-extension sst-dev.opencode-v2
fi
if ! code --list-extensions 2>/dev/null | grep -Fxq "$EXTENSION_ID"; then
  echo "Installing VS Code extension $EXTENSION_ID..."
  code --install-extension "$EXTENSION_ID"
fi

for distro in "${DISTROS[@]}"; do
  image="ros:${distro}-ros-base"
  if ! docker image inspect "$image" >/dev/null 2>&1; then
    echo "Pulling $image..."
    docker pull "$image"
  else
    echo "Already have $image"
  fi
done

if [ ! -f "$REPO_ROOT/rag/corpus.jsonl" ]; then
  echo "Building the ROS 2 reference index. This clones several upstream repositories and may take a while..."
  make -C "$REPO_ROOT" data
fi

echo "Installing ros2-inkling locally on this laptop (HOST is not set)..."
env -u HOST make -C "$REPO_ROOT" install

echo
echo "Environment ready. Next run:"
echo "  ROS2GEN_API=http://192.168.1.34:8081/v1 app/run.sh humble"
echo "  # choose jazzy instead when starting a Jazzy workspace"
echo "  # OpenCode uses an isolated VS Code profile at $VS_CODE_HOME"
