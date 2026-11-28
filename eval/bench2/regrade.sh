#!/usr/bin/env bash
# Re-grade existing workspaces (no agent run): results/<label>/regrade.tsv
HERE="$(cd "$(dirname "$0")" && pwd)"
for label in "$@"; do
  out="$HERE/results/$label/regrade.tsv"; printf 'id\tbuild\tstart\tbehaviour\tdetail\n' > "$out"
  for ws in "$HERE"/results/$label/t??; do
    id=$(basename "$ws"); g=$("$HERE/grade.sh" "$ws" "$id" 2>&1 < /dev/null); first=$(echo "$g" | head -1)
    b=$(echo "$first" | sed -n 's/.*build=\([^ ]*\).*/\1/p'); s=$(echo "$first" | sed -n 's/.*start=\([^ ]*\).*/\1/p'); f=$(echo "$first" | sed -n 's/.*behaviour=\([^ ]*\).*/\1/p')
    printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$b" "$s" "$f" "$(echo "$g" | sed -n 2p | cut -c1-160)" >> "$out"
  done
done
echo REGRADE DONE >> "$HERE/results/regrade.flag"
