#!/usr/bin/env bash
# After the OpenCode rerun: Claude Code on the fine-tuned model, then grade it the same way.
cd "$(dirname "$0")"
while pgrep -f "run.sh finetuned_v2" >/dev/null; do sleep 60; done
export PATH=$HOME/.local/bin:$PATH
./run_claude.sh claude_finetuned > results/claude_finetuned.log 2>&1 < /dev/null
./regrade.sh claude_finetuned > /dev/null 2>&1
echo CLAUDE DONE >> results/claude.flag
