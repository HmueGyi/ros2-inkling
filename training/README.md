# Inkling-2-Mini ROS 2 specialist: training package for Brev

LoRA fine-tuning of `thinkingmachines/Inkling-2-Mini` on ROS 2 package, node and tutorial data.
Built for an instance with one or two RTX PRO 6000 Blackwell cards (96 GB each).

## Requirements

- GPU with at least 64 GB memory per card (the model loads at about 53 GB in bf16)
- Docker with the NVIDIA runtime, about 80 GB free disk
- A Hugging Face token in `HF_TOKEN` if the model download asks for one

## Steps on the instance

```bash
cd brev_training
export HF_TOKEN=hf_...        # only if needed
./setup.sh                    # builds the image, downloads and checksums the model
./run.sh smoke                # 3 steps per GPU, about 3 minutes; check it ends with DONE
docker logs -f inkling-train
./run.sh                      # full run, in the background
docker logs -f inkling-train  # step, loss, tokens/s, ETA and cost so far
```

After a stop or crash: `RESUME=1 ./run.sh` continues from `out/checkpoint`.

## Settings

Set as environment variables in front of `./run.sh`.

| Variable | Default | Meaning |
|---|---|---|
| `NGPU` | all cards | number of cards to use |
| `EPOCHS` | 1 | passes over the data (fractions allowed) |
| `MAX_HOURS` | 7 | hard stop for training; the adapter is still saved |
| `COST_PER_HOUR` | 4.69 | only used to print running cost |
| `LR` | 1e-4 | learning rate |
| `LORA_R` | 32 | LoRA rank |
| `GRAD_ACC` | 8 | examples per optimizer step, per card |
| `MAX_TOKENS` | 8192 | longer examples are truncated (none are, at this value) |
| `SAVE_EVERY` | 50 | checkpoint interval in steps |
| `TRAIN_FILES` | both train files | comma-separated files in `data/` |

## Data (`data/`)

| File | Examples | Content |
|---|---|---|
| `ros2_code_train.jsonl` | 3,246 | packages, node/launch/config files and tutorials for Humble, Jazzy, Kilted, Lyrical |
| `ros2_code_eval.jsonl` | 79 | held-out examples of the same kind |
| `ros2_releases_train.jsonl` | 448 | release dates, tags and platforms |
| `ros2_releases_eval.jsonl` | 49 | held-out release questions |

Sources: ros2/examples, ros2/demos, ros2_documentation, Nav2 (code, tutorials, docs), MoveIt 2
(code, tutorials), ros2_control (core, controllers, demos). Licences: Apache 2.0, BSD, LGPL (Nav2), CC-BY 4.0 (docs).
About 5.4 million tokens per epoch.

## Outputs (`out/`)

- `lora_adapter/`: the trained adapter. Copy this back before shutting the instance down.
- `summary.json`: held-out loss before and after, speed, hours, cost
- `samples.json`: a few generated answers next to the reference answers
- `train.log`: the progress lines

```bash
# from your own machine
scp -r <instance>:brev_training/out ./out_brev
```

## Notes

- Each card runs one process with its own copy of the model. Only LoRA gradients are averaged between cards.
- Batch size is one example per forward pass. Padding and batching are not used because they are unverified on this architecture.
- The two-card path has not been run anywhere yet, which is what `./run.sh smoke` is for.
