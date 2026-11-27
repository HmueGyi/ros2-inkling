#!/usr/bin/env bash
# Start training in the background. Usage:
#   ./run.sh smoke     3 steps on each GPU, to check everything works (about 3 minutes)
#   ./run.sh           full run
#   RESUME=1 ./run.sh  continue from out/checkpoint after a stop or crash
# Settings (override on the command line, e.g. MAX_HOURS=5 ./run.sh):
set -euo pipefail
cd "$(dirname "$0")"
NGPU="${NGPU:-$(nvidia-smi --query-gpu=index --format=csv,noheader | wc -l)}"
export COST_PER_HOUR="${COST_PER_HOUR:-4.69}"   # only used to print running cost
export MAX_HOURS="${MAX_HOURS:-7}"              # hard stop for training (7 h x $4.69 = ~$33)
ARGS=()
if [ "${1:-}" = "smoke" ]; then
  ARGS=(-e MAX_STEPS=3 -e BASE_EVAL=0 -e EVAL_N=4 -e N_SAMPLES=1 -e OUT=/ft/out_smoke -e SAVE_EVERY=1000)
fi
MULTI=(); [ "$NGPU" -gt 1 ] && MULTI=(--multi_gpu)
docker rm -f inkling-train >/dev/null 2>&1 || true
docker run -d --name inkling-train --gpus all --ipc=host -v "$PWD:/ft" \
  -e HF_HUB_OFFLINE=1 -e TOKENIZERS_PARALLELISM=false \
  -e COST_PER_HOUR -e MAX_HOURS \
  $(for v in EPOCHS LR LORA_R GRAD_ACC MAX_TOKENS MAX_STEPS SAVE_EVERY EVAL_EVERY EVAL_N BASE_EVAL GRAD_CKPT RESUME N_SAMPLES TRAIN_FILES EVAL_FILES; do [ -n "${!v:-}" ] && printf -- "-e %s=%s " "$v" "${!v}"; done) \
  "${ARGS[@]}" --entrypoint python3 inkling-train \
  -m accelerate.commands.launch "${MULTI[@]}" --num_processes "$NGPU" /ft/train.py
echo "started on $NGPU GPU(s). Follow with:  docker logs -f inkling-train"
