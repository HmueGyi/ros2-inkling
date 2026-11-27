#!/usr/bin/env bash
# One-time setup on the Brev instance: build the training image and download the model (~20 GB).
set -euo pipefail
cd "$(dirname "$0")"
command -v docker >/dev/null || { echo "docker not found"; exit 1; }
nvidia-smi --query-gpu=index,name,memory.total --format=csv
echo "free disk: $(df -h . | tail -1 | awk '{print $4}') (need ~80 GB)"

docker build -t inkling-train .

if [ ! -f model/model-00001-of-00001.safetensors ]; then
  mkdir -p model
  docker run --rm -e HF_TOKEN="${HF_TOKEN:-}" -v "$PWD/model:/model" --entrypoint hf inkling-train \
    download thinkingmachines/Inkling-2-Mini --local-dir /model
fi
echo "65e60f51aa1284d4fb022584908c315270334d991828bb774af60584523539d1  model/model-00001-of-00001.safetensors" | sha256sum -c
echo "setup complete"
