#!/usr/bin/env bash
# Runs on the laptop. Drives the Brev instance from setup to deletion:
#   wait for setup -> smoke test (2 GPUs, falls back to 1) -> full training -> copy outputs here
#   -> upload the LoRA adapter to a PRIVATE Hugging Face repo -> delete the instance.
# The instance is deleted only after the adapter is copied here and checked.
# Log: brev_run/orchestrate.log
# Usage: HF_REPO=<user>/<repo> INST=<instance> ./training/brev_orchestrate.sh   (after brev create + copying training/ to ~/brev_training)
set -uo pipefail
INST="${INST:-ros2-train}"
REPO="${HF_REPO:?set HF_REPO=<user>/<repo> (created private)}"
HERE="$(cd "$(dirname "$0")" && pwd)"; RUN="$HERE/brev_run"; mkdir -p "$RUN"
LOG="$RUN/orchestrate.log"
SSH=(ssh -F "$HOME/.brev/ssh_config" -o BatchMode=yes -o ConnectTimeout=30 -o ServerAliveInterval=30 -n "$INST")
log() { echo "$(date +%H:%M:%S) $*" | tee -a "$LOG"; }
r() { "${SSH[@]}" "$@" 2>&1 | grep -v "Pseudo-terminal"; return "${PIPESTATUS[0]}"; }
die() { log "STOPPED: $*  (instance left running so you can look; delete it with: brev delete $INST)"; exit 1; }

wait_container() {   # wait until the inkling-train container exits; print its last log lines
  while r 'docker ps -q -f name=^inkling-train$' | grep -q .; do sleep 60; done
  r 'docker logs inkling-train 2>&1 | grep -E "^[0-9]{2}:[0-9]{2}:[0-9]{2}|Traceback|Error" | tail -12' | tee -a "$LOG"
}

if [ "${START_AT:-}" != "train" ]; then
log "waiting for setup on $INST"
until r 'grep -q "setup complete" ~/brev_training/setup.log' >/dev/null; do
  r 'pgrep -f "[s]etup.sh" >/dev/null' >/dev/null || { r 'tail -20 ~/brev_training/setup.log' >> "$LOG"; die "setup.sh ended without 'setup complete'"; }
  sleep 60
done
log "setup complete"

NGPU=2
log "smoke test on $NGPU GPUs"
r "cd ~/brev_training && NGPU=$NGPU ./run.sh smoke" >> "$LOG"
wait_container
if ! r 'grep -q "DONE" ~/brev_training/out_smoke/train.log' >/dev/null; then
  log "2-GPU smoke test failed; trying 1 GPU"
  NGPU=1
  r "cd ~/brev_training && NGPU=1 ./run.sh smoke" >> "$LOG"
  wait_container
  r 'grep -q "DONE" ~/brev_training/out_smoke/train.log' >/dev/null || die "smoke test failed on 1 GPU too"
fi
log "smoke test passed on $NGPU GPU(s): $(r 'grep -o "[0-9]* tok/s" ~/brev_training/out_smoke/train.log | tail -1')"

else
  NGPU="${NGPU:-2}"; log "skipping setup and smoke test (START_AT=train)"
fi

if [ "${RESUME:-0}" = 1 ]; then
  log "resuming training from out/checkpoint on $NGPU GPU(s), MAX_TOKENS=${MAX_TOKENS:-4096}"
  r "cd ~/brev_training && NGPU=$NGPU RESUME=1 MAX_TOKENS=${MAX_TOKENS:-4096} MAX_HOURS=${MAX_HOURS:-6} ./run.sh" >> "$LOG"
else
  log "full training on $NGPU GPU(s) (hard stop MAX_HOURS=${MAX_HOURS:-6})"
  r "cd ~/brev_training && rm -rf out && NGPU=$NGPU MAX_TOKENS=${MAX_TOKENS:-4096} MAX_HOURS=${MAX_HOURS:-6} ./run.sh" >> "$LOG"
fi
sleep 120
r 'grep -E "step|EVAL" ~/brev_training/out/train.log | tail -3' | tee -a "$LOG"
wait_container
r 'test -f ~/brev_training/out/lora_adapter/adapter_model.safetensors' >/dev/null || die "no adapter was saved"

log "copying outputs to $RUN/out"
# the container writes as root with owner-only files: hand them to the login user first
r 'docker run --rm -v ~/brev_training/out:/o --entrypoint chown inkling-train -R $(id -u):$(id -g) /o' >> "$LOG"
rsync -a -e "ssh -F $HOME/.brev/ssh_config -o BatchMode=yes" "$INST:brev_training/out/" "$RUN/out/" || die "copy failed"
python3 - "$RUN/out" <<'EOF' || die "copied adapter failed its check"
import json, os, sys
import struct
d = os.path.join(sys.argv[1], "lora_adapter")
cfg = json.load(open(os.path.join(d, "adapter_config.json")))
with open(os.path.join(d, "adapter_model.safetensors"), "rb") as f:     # safetensors header: 8-byte length + JSON
    header = json.loads(f.read(struct.unpack("<Q", f.read(8))[0]))
n = len([k for k in header if k != "__metadata__"])
assert n > 0, "adapter has no tensors"
print(f"adapter ok: {n} tensors, r={cfg.get('r')}, base={cfg.get('base_model_name_or_path')}")
EOF
log "adapter verified locally"

log "uploading to Hugging Face: $REPO (private)"
python3 - "$RUN/out" "$REPO" <<'EOF' >> "$LOG" 2>&1 || die "upload failed (adapter is safe in brev_run/out)"
import json, os, sys
from huggingface_hub import HfApi
out, repo = sys.argv[1], sys.argv[2]
s = json.load(open(os.path.join(out, "summary.json")))
card = f"""---
base_model: thinkingmachines/Inkling-2-Mini
library_name: peft
license: apache-2.0
tags: [lora, ros2, robotics]
---
# Inkling 2 Mini, ROS 2 package and node LoRA

LoRA adapter for `thinkingmachines/Inkling-2-Mini`, trained on ROS 2 packages, node, launch and config
files and tutorials for Humble, Jazzy, Kilted and Lyrical (ros2/examples, ros2/demos, ROS 2 docs, Nav2,
MoveIt 2, ros2_control), plus ROS 2 release facts.

| | |
|---|---|
| Training examples | {s.get('train_examples')} |
| Tokens per epoch | {s.get('tokens_per_epoch')} |
| Epochs | {s.get('epochs')} (steps {s.get('steps')} of {s.get('steps_planned')}{'; stopped early: ' + s['stopped_early'] if s.get('stopped_early') else ''}) |
| GPUs | {s.get('gpus')} x RTX PRO 6000 Blackwell |
| Held-out loss before / after | {s.get('eval_loss_base')} / {s.get('eval_loss_tuned')} |
| Training hours | {round(s.get('train_seconds', 0) / 3600, 2)} |

LoRA on the attention projections (q, k, v, o) of the language model. Experts and router frozen.
Training data comes from projects under Apache 2.0, BSD, LGPL (Nav2) and CC-BY 4.0 (docs).
"""
open(os.path.join(out, "lora_adapter", "README.md"), "w").write(card)
api = HfApi()
api.create_repo(repo, private=True, exist_ok=True)
api.upload_folder(repo_id=repo, folder_path=os.path.join(out, "lora_adapter"), commit_message="LoRA adapter")
for f in ("summary.json", "samples.json", "train.log"):
    p = os.path.join(out, f)
    if os.path.exists(p):
        api.upload_file(path_or_fileobj=p, path_in_repo=f"training/{f}", repo_id=repo)
print("uploaded https://huggingface.co/" + repo)
EOF
log "uploaded: https://huggingface.co/$REPO"

log "deleting instance $INST to stop billing"
brev delete "$INST" >> "$LOG" 2>&1 && log "instance deleted" || log "WARNING: delete failed; run: brev delete $INST"
log "ALL DONE"
