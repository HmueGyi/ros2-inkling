#!/usr/bin/env bash
# Runs on the Spark, one heavy job at a time. Waits for the fine-tuned agent benchmark, then:
# tuned: one-shot bench + facts quiz -> base server: facts quiz -> no server: held-out loss -> tuned server again.
set -uo pipefail
C=~/compare; mkdir -p $C; cd ~/ros2_rag
log() { echo "$(date +%H:%M:%S) $*" | tee -a $C/compare.log; }
while pgrep -f "[a]gent_bench.sh" >/dev/null; do sleep 30; done
log "agent benchmark (fine-tuned) finished: $(tail -1 ~/agent_bench_ros2.log)"

log "one-shot generator benchmark, fine-tuned"
rm -f $C/oneshot_tuned.jsonl
python3 ros2gen.py bench tasks.jsonl --out $C/oneshot_tuned.jsonl > $C/oneshot_tuned.log 2>&1 < /dev/null
log "$(tail -1 $C/oneshot_tuned.log)"
log "facts quiz, fine-tuned: $(python3 $C/facts_eval.py ~/brev_training/data/ros2_releases_eval.jsonl $C/facts_tuned.json 2>&1 | tail -1)"

log "switching to the base model"
./ros2gen.sh stop >/dev/null; ./ros2gen.sh server base >> $C/compare.log 2>&1
log "facts quiz, base: $(python3 $C/facts_eval.py ~/brev_training/data/ros2_releases_eval.jsonl $C/facts_base.json 2>&1 | tail -1)"

log "held-out loss, base vs fine-tuned (server stopped)"
./ros2gen.sh stop >/dev/null
docker run --rm --gpus all --ipc=host -e HF_HUB_OFFLINE=1 -v ~/inkling-ft:/ft -v ~/brev_training/data:/data -v $C:/c \
  --entrypoint python3 inkling-train:latest /c/heldout_loss.py /ft/model /ft/ros2_merge/lora_adapter /data /c/heldout.json \
  2>&1 | grep -E "^(base|tuned) |Error|Traceback" | tee -a $C/compare.log

log "restarting the fine-tuned server"
./ros2gen.sh server >> $C/compare.log 2>&1
log "COMPARE DONE"
