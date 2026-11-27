#!/usr/bin/env bash
# After eval/run_compare.sh: measure generation speed of the fine-tuned and the base model on an idle GPU,
# keeping each server's vLLM log (tokens/s and speculative-decoding acceptance). Ends on the fine-tuned server.
set -uo pipefail
C=~/compare; cd ~/ros2_rag
log() { echo "$(date +%H:%M:%S) $*" | tee -a $C/speed.log; }
until grep -q "COMPARE DONE" $C/compare.log 2>/dev/null; do pgrep -f "[r]un_compare.sh" >/dev/null || break; sleep 60; done
for v in ros2 base; do
  ./ros2gen.sh status | grep -q "model: $( [ $v = ros2 ] && echo inkling-ros2 || echo thinkingmachines )" || { ./ros2gen.sh stop >/dev/null; ./ros2gen.sh server $v >> $C/speed.log 2>&1; }
  docker logs inkling > $C/vllm_before_$v.log 2>&1
  log "$v: $(python3 $C/speed_test.py $C/speed_$v.json 2>&1 | tail -1)"
  docker logs inkling 2>&1 | grep -E "SpecDecoding" | tail -6 | grep -o "Mean acceptance length: [0-9.]*" | tr '\n' ' ' | sed "s/^/$v spec decoding: /" | tee -a $C/speed.log; echo | tee -a $C/speed.log
done
./ros2gen.sh stop >/dev/null; ./ros2gen.sh server ros2 >> $C/speed.log 2>&1
log "SPEED DONE"
