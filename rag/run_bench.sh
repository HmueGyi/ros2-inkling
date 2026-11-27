#!/usr/bin/env bash
cd "$(dirname "$0")"
python3 ros2gen.py bench tasks.jsonl --out bench_rag.jsonl
python3 ros2gen.py bench tasks.jsonl --no-rag --out bench_plain.jsonl
