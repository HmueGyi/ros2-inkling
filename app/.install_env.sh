#!/usr/bin/env bash
# Prepare this laptop for the Inkling workspace launcher.
# Usage: app/.install_env.sh [humble|jazzy|both]
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$APP_DIR/.." && pwd)"
DISTRO_SET="${1:-both}"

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
python3 - <<'PY' || die "Python 3.10 or newer is required."
import sys
raise SystemExit(0 if sys.version_info >= (3, 10) else 1)
PY

python3 - <<'PY' || die "Tkinter is missing. Install it with: sudo apt install python3-tk"
import tkinter
PY

docker info >/dev/null 2>&1 || die "Docker is not running or this user cannot access Docker. Start Docker and check app/README.md."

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
echo "  ./run.sh humble"
echo "  # or: ./run.sh jazzy"
echo "  # The Tkinter window will prepare the selected workspace."
