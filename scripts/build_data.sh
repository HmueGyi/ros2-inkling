#!/usr/bin/env bash
# Build everything generated from the sources:
#   rag/corpus.jsonl                 reference index for retrieval (all distros)
#   dataset/out/{train,eval}.jsonl   ROS 2 code fine-tuning set
#   training/data/*.jsonl            the files training/train.py reads (code set + release-facts set)
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"
[ -d "${ROS2_SOURCES:-$R/dataset/sources}" ] || "$R/scripts/fetch_sources.sh"
python3 "$R/dataset/build_dataset.py"
mkdir -p "$R/training/data"
cp "$R/dataset/out/train.jsonl" "$R/training/data/ros2_code_train.jsonl"
cp "$R/dataset/out/eval.jsonl"  "$R/training/data/ros2_code_eval.jsonl"
cat "$R/dataset/releases/train.jsonl" "$R/dataset/releases/github_train.jsonl" > "$R/training/data/ros2_releases_train.jsonl"
cat "$R/dataset/releases/eval.jsonl"  "$R/dataset/releases/github_eval.jsonl"  > "$R/training/data/ros2_releases_eval.jsonl"
wc -l "$R"/training/data/*.jsonl "$R/rag/corpus.jsonl"
