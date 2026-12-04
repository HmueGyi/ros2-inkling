#!/usr/bin/env bash
# Check mr_robot's llama.cpp API and open a ROS 2 workspace in VS Code.
# Usage: ROS2GEN_API=http://192.168.1.34:8081/v1 app/run.sh [humble|jazzy] [workspace-name]
set -euo pipefail
export PATH="$HOME/.opencode/bin:$HOME/.local/bin:$PATH"

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$APP_DIR/.." && pwd)"
DISTRO="${1:-humble}"
WORKSPACE_NAME="${2:-inkling_${DISTRO}}"
API="${ROS2GEN_API:-http://192.168.1.34:8081/v1}"
API="${API%/}"
ROOT="${ROS2_AGENT_ROOT:-$HOME/ros2_agent_ws}"
WORKSPACE="$ROOT/$WORKSPACE_NAME"
VS_CODE_HOME="${ROS2_VSCODE_HOME:-$HOME/.local/share/ros2-inkling-vscode}"
VSCODE_USER_DATA_DIR="$VS_CODE_HOME/user-data"

die() { echo "ERROR: $*" >&2; exit 1; }
case "$DISTRO" in humble|jazzy) ;; *) die "Distro must be humble or jazzy." ;; esac
[[ "$WORKSPACE_NAME" =~ ^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$ ]] || die "Workspace name may contain letters, numbers, _ and - only."

for cmd in curl python3 docker code ros2agent opencode; do
  command -v "$cmd" >/dev/null 2>&1 || die "'$cmd' is not installed/on PATH. Run app/.install_env.sh $DISTRO first."
done

OPENCODE_VERSION="$(opencode --version 2>/dev/null || true)"
[[ "$OPENCODE_VERSION" =~ opencode\ v?2\. ]] || die "OpenCode v2 is required; found: ${OPENCODE_VERSION:-unknown}. Run app/.install_env.sh $DISTRO."

docker info >/dev/null 2>&1 || die "Docker is not running or this user cannot access Docker."
docker image inspect "ros:${DISTRO}-ros-base" >/dev/null 2>&1 || die "Missing ros:${DISTRO}-ros-base. Run app/.install_env.sh $DISTRO."

API_KEY="${ROS2GEN_API_KEY:-}"
AUTH_ARGS=()
if [ -n "$API_KEY" ]; then AUTH_ARGS=(-H "Authorization: Bearer $API_KEY"); fi
MODELS="$(curl -fsS --connect-timeout 5 --max-time 15 -H 'Accept: application/json' "${AUTH_ARGS[@]}" "$API/models")" \
  || die "Cannot reach $API/models. Check mr_robot, Wi-Fi/LAN, port 8081 and the llama-server."
MODEL="$(printf '%s' "$MODELS" | python3 -c 'import json,sys; print((json.load(sys.stdin).get("data") or [{}])[0].get("id", ""))')" \
  || die "The model list was not valid JSON."
[ -n "$MODEL" ] || die "No model ID was returned by $API/models."

SLOTS_URL="${API%/v1}/slots"
SLOTS="$(curl -fsS --connect-timeout 2 --max-time 3 -H 'Accept: application/json' "${AUTH_ARGS[@]}" "$SLOTS_URL" 2>/dev/null || true)"
if [ -n "$SLOTS" ] && printf '%s' "$SLOTS" | python3 -c 'import json,sys; raise SystemExit(0 if any(s.get("is_processing") for s in json.load(sys.stdin)) else 1)' 2>/dev/null; then
  echo "WARNING: llama-server already has an active request. Its --parallel 1 slot may delay new chat messages."
fi

mkdir -p "$ROOT"
if [ -f "$WORKSPACE/ros2.json" ]; then
  EXISTING_DISTRO="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("distro", ""))' "$WORKSPACE/ros2.json")"
  [ "$EXISTING_DISTRO" = "$DISTRO" ] || die "$WORKSPACE exists with ROS 2 $EXISTING_DISTRO; choose the matching distro or another workspace name."
else
  ROS2_AGENT_ROOT="$ROOT" ros2agent new "$WORKSPACE_NAME" "$DISTRO"
fi

sync_config() {
  local template="$1" target="$2"
  mkdir -p "$(dirname "$target")"
  if [ -e "$target" ] && ! cmp -s "$template" "$target"; then
    local backup="$target.backup.$(date +%Y%m%d-%H%M%S)"
    cp -p "$target" "$backup"
    echo "Backed up existing config: $backup"
  fi
  if [ ! -e "$target" ] || ! cmp -s "$template" "$target"; then cp "$template" "$target"; fi
}

sync_config "$REPO_ROOT/agent/ros2-specialist/template/.vscode/settings.json" "$WORKSPACE/.vscode/settings.json"
sync_config "$REPO_ROOT/agent/ros2-specialist/template/.vscode/extensions.json" "$WORKSPACE/.vscode/extensions.json"

mkdir -p "$VSCODE_USER_DATA_DIR"
if ! code --list-extensions 2>/dev/null | grep -Fxq 'sst-dev.opencode'; then
  die "OpenCode VS Code extension is not installed. Run app/.install_env.sh $DISTRO first."
fi

PRIVATE_CONFIG_DIR="$VS_CODE_HOME/workspace-configs/$WORKSPACE_NAME"
PRIVATE_CONFIG="$PRIVATE_CONFIG_DIR/opencode.json"
mkdir -p "$PRIVATE_CONFIG_DIR"
chmod 700 "$VS_CODE_HOME/workspace-configs"
chmod 700 "$PRIVATE_CONFIG_DIR"
ROS2_CONFIG_API="$API" ROS2_CONFIG_API_KEY="${API_KEY:-local}" ROS2_CONFIG_MODEL="$MODEL" \
  ROS2_CONFIG_OPENCODE_MODEL="$([[ "$MODEL" = "inkling-2-mini" ]] && echo local/inkling-2-mini || echo local/ros2)" \
  python3 - "$REPO_ROOT/agent/ros2-specialist/template/opencode.json" "$PRIVATE_CONFIG" <<'PY'
import json, os, sys
template, target = sys.argv[1:]
with open(template, encoding="utf-8") as stream:
    config = json.load(stream)
config["model"] = os.environ["ROS2_CONFIG_OPENCODE_MODEL"]
provider = config["providers"]["local"]
provider["settings"]["baseURL"] = os.environ["ROS2_CONFIG_API"]
provider["settings"]["apiKey"] = os.environ["ROS2_CONFIG_API_KEY"]
for model in provider["models"].values():
    model["modelID"] = os.environ["ROS2_CONFIG_MODEL"]
    model["name"] = os.environ["ROS2_CONFIG_MODEL"]
with open(target, "w", encoding="utf-8") as stream:
    json.dump(config, stream, indent=2)
    stream.write("\n")
os.chmod(target, 0o600)
PY

WORKSPACE_CONFIG="$WORKSPACE/opencode.json"
if [ -L "$WORKSPACE_CONFIG" ] && [ "$(readlink -f "$WORKSPACE_CONFIG")" = "$PRIVATE_CONFIG" ]; then
  :
else
  if [ -e "$WORKSPACE_CONFIG" ] || [ -L "$WORKSPACE_CONFIG" ]; then
    backup="$WORKSPACE_CONFIG.backup.$(date +%Y%m%d-%H%M%S)"
    cp -a "$WORKSPACE_CONFIG" "$backup"
    rm -f "$WORKSPACE_CONFIG"
    echo "Backed up existing config: $backup"
  fi
  ln -s "$PRIVATE_CONFIG" "$WORKSPACE_CONFIG"
fi

export ROS2GEN_API="$API"
export ROS2GEN_API_KEY="${API_KEY:-local}"
export ROS2GEN_MODEL="$MODEL"
export ROS2_MODEL_NAME="$MODEL"
if [ "$MODEL" = "inkling-2-mini" ]; then
  export ROS2_OPENCODE_MODEL="local/inkling-2-mini"
else
  export ROS2_OPENCODE_MODEL="local/ros2"
fi

echo "Server: $API"
echo "Model:  $MODEL"
echo "ROS 2:  $DISTRO"
echo "VS Code workspace: $WORKSPACE"
echo "Opening OpenCode chat extension..."
cd "$REPO_ROOT"
export ROS2_AGENT_ROOT="$ROOT"
export ROS2_VSCODE_USER_DATA_DIR="$VSCODE_USER_DATA_DIR"
exec ros2agent vscode "$WORKSPACE_NAME"
