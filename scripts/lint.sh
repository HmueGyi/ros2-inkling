#!/usr/bin/env bash
# Static checks used by CI and `make lint`: shell syntax, Python syntax, JSON/JSONL validity, executable bits.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0; n=0
while IFS= read -r f; do n=$((n+1)); bash -n "$f" || { echo "shell syntax: $f"; fail=1; }; done < <(git ls-files '*.sh' 'agent/ros2-specialist/bin/*')
while IFS= read -r f; do n=$((n+1)); python3 -m py_compile "$f" 2>/dev/null || { echo "python syntax: $f"; fail=1; }; done < <(git ls-files '*.py')
while IFS= read -r f; do n=$((n+1)); python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$f" 2>/dev/null || { echo "invalid JSON: $f"; fail=1; }; done < <(git ls-files '*.json')
while IFS= read -r f; do n=$((n+1)); python3 -c "
import json,sys
for i,l in enumerate(open(sys.argv[1]),1):
    l=l.strip()
    if l: json.loads(l)
" "$f" 2>/dev/null || { echo "invalid JSONL: $f"; fail=1; }; done < <(git ls-files '*.jsonl')
while IFS= read -r f; do [ "$f" = eval/bench2/lib.sh ] && continue; [ -x "$f" ] || { echo "not executable: $f"; fail=1; }; done < <(git ls-files 'scripts/*.sh' 'agent/ros2-specialist/bin/*' 'eval/*.sh' 'eval/bench2/*.sh' 'rag/*.sh' 'training/*.sh')
for id in $(python3 -c "import json;[print(json.loads(l)['id']) for l in open('eval/bench2/tasks.jsonl')]"); do
  [ -f "eval/bench2/checks/$id.sh" ] || { echo "bench2 task $id has no check"; fail=1; }
done
find . -name __pycache__ -path './*' -prune -exec rm -rf {} + 2>/dev/null
[ $fail = 0 ] && echo "lint: $n files OK" || { echo "lint: FAILED"; exit 1; }
