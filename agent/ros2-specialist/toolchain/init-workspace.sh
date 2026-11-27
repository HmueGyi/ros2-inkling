#!/bin/sh
# Runs once in a fresh workspace (cwd = the workspace). Links the tools and seeds the first verdict.
# Harness binds AGENTS.md and the skills itself. Run by hand (no HARNESS_WORKSPACE), it copies them
# into the workspace so a plain `opencode` started here reads them as project instructions.
set -e
DSH="${HARNESS_DSH_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"
mkdir -p src tools .harness
for t in ros2ref ros2check ros2exec; do ln -sf "$DSH/bin/$t" "tools/$t"; done
if [ -z "${HARNESS_WORKSPACE:-}" ]; then
  [ -f AGENTS.md ] || cp "$DSH/AGENTS.md" AGENTS.md
  mkdir -p skills && cp -R "$DSH/skills/." skills/
fi
[ -f .harness/verdict.json ] || cat > .harness/verdict.json <<JSON
{ "spec": 1, "ready": false, "summary": "No packages yet",
  "findings": [],
  "phases": [{ "id": "write", "name": "Write", "state": "active" },
             { "id": "build", "name": "Build", "state": "pending" },
             { "id": "run", "name": "Start check", "state": "pending" }],
  "updatedAt": "$(date -u +%Y-%m-%dT%H:%M:%SZ)" }
JSON
