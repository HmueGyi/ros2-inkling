#!/usr/bin/env bash
# Grade every task against its reference solution: every check must PASS here before models are graded.
cd "$(dirname "$0")"; : > validate.log
while IFS= read -r l; do
  id=$(python3 -c "import json,sys;print(json.loads(sys.argv[1])[\"id\"])" "$l"); d=$(python3 -c "import json,sys;print(json.loads(sys.argv[1])[\"distro\"])" "$l")
  printf "%s %-8s %s\n" $id $d "$(./grade.sh ~/bench2/refws/$d $id 2>&1 < /dev/null | head -4 | tr "\n" " " | cut -c1-300)" >> validate.log
done < tasks.jsonl
echo VALIDATE DONE >> validate.log
